"""Bounded validation-only training queue; reuse the approved scientific engine."""
from copy import deepcopy
from time import perf_counter
import psutil
from xtrust.application.candidate_registry import digest
from xtrust.application.model_selection import preflight, locked_selection_protocol
from xtrust.science.model_training import run_experiment
from xtrust.domain.locked_protocol import training_plan


def prepare_queue(prepared, roles, registry, protocol, task, requests):
    approval = registry.require(prepared, roles)
    plan = locked_selection_protocol(protocol)
    if plan['mode'] in ('test', 'holdout', 'nested'):
        raise ValueError('Training queue requires ordinary locked CV')
    if not isinstance(requests, list) or not 1 <= len(requests) <= 8:
        raise ValueError('Queue requires 1–8 requests')
    requests = deepcopy(requests)
    for request in requests:
        if set(request) != {'name', 'params'}:
            raise ValueError('Invalid training request')
        preflight(prepared, protocol, task, [request], plan['mode'], plan['k'], plan['seed'], plan['gap'])
    if len({digest(r) for r in requests}) != len(requests):
        raise ValueError('Duplicate training request')
    return dict(task=task, requests=requests, plan=plan, pipeline_id=approval.identity,
                role_identity=roles.identity, source=prepared.manifest['source_sha256'])


def run_queue(records, prepared, roles, registry, protocol, config, *, progress=None, cancelled=None, lifecycle=None):
    if config != prepare_queue(prepared, roles, registry, protocol, config['task'], config['requests']):
        raise ValueError('Stale training queue')
    config = deepcopy(config)
    p = config['plan']; results = []; started = perf_counter()
    plan = training_plan(protocol, prepared, p['mode'], p['k'], p['seed'], p['gap'])
    expected = digest([(sorted(f['train_ids']), sorted(f['validation_ids'])) for f in plan['folds']])
    def check():
        if cancelled and cancelled():
            raise ValueError('Training queue cancelled')
    total = len(config['requests']) * len(plan['folds'])
    completed = 0
    telemetry = []
    process = psutil.Process()
    process.cpu_percent(None)
    def emit(state, **details):
        event = dict(state=state, completed_folds=completed, total_work=total,
                          percent=100 * completed / total, elapsed_seconds=perf_counter()-started,
                          rss_bytes=process.memory_info().rss, cpu_percent=process.cpu_percent(None), **details)
        telemetry.append(deepcopy(event))
        if lifecycle:
            lifecycle(deepcopy(event))
    # Keep the legacy progress callback fold-only; lifecycle events use a separate callback.
    emit("RUNNING")
    try:
        for index, request in enumerate(config['requests']):
            check()
            def observe(fold):
                nonlocal completed
                check()
                completed += 1
                emit("RUNNING", candidate=index+1, fold=fold['fold'], metrics=deepcopy(fold['metrics']), fit_ms=fold['fit_ms'], predict_ms=fold['predict_ms'],
                     curves={key: deepcopy(fold[key]) for key in ('training_loss', 'validation_loss', 'learning_rate', 'internal_validation', 'training_control') if key in fold})
                if progress:
                    progress(dict(candidate=index+1, total_candidates=len(config['requests']),
                                  fold=fold['fold'], total_folds=len(plan['folds']), elapsed_seconds=perf_counter()-started))
            result = run_experiment(records, prepared, config['task'], request['name'], p['mode'], p['k'], p['seed'], p['gap'], request['params'], protocol, fold_observer=observe, cancelled=cancelled)
            check()
            actual = digest([(sorted(f['train_ids']), sorted(f['evaluation_ids'])) for f in result['folds']])
            if actual != expected or result['outer_test_used'] or result['outer_validation_used']:
                raise RuntimeError('Training scope mismatch')
            results.append(result)
        check()
        if config != prepare_queue(prepared, roles, registry, protocol, config['task'], config['requests']):
            raise ValueError('Stale training queue after fit')
    except Exception as exc:
        emit("CANCELLED" if str(exc) == 'Training queue cancelled' else "FAILED")
        raise
    emit("COMPLETE")
    return dict(schema='xtrust-training-queue-v1', configuration=config, configuration_sha256=digest(config), membership_sha256=expected, results=results, telemetry=telemetry, outer_test_used=False, outer_validation_used=False)


def prepare_search_handoff(prepared, roles, registry, protocol, candidates, workflow, receipt, report):
    """Resolve a current registered search winner; never trust editable UI parameters."""
    from xtrust.application.model_search import prepare_search
    c = report['configuration']
    expected = prepare_search(prepared, roles, registry, protocol, c['task'], c['origin'],
                              c['strategy'], c['objective'], c['spaces'], c['budget'],
                              c['search_seed'], c['prune'], c['patience'])
    if (c != expected or receipt.get('channel') != 'search'
            or receipt.get('configuration') != c or receipt.get('artifact_sha256') != digest(report)
            or receipt.get('source_sha256') != prepared.manifest['source_sha256']
            or report.get('status') != 'COMPLETE' or not report.get('ranking')
            or report['best_trial'] != report['ranking'][0]):
        raise ValueError('Invalid or stale search handoff')
    trial = next((t for t in report['trials'] if t['trial_id'] == report['best_trial']), None)
    if trial is None or trial['status'] != 'COMPLETE':
        raise ValueError('No completed search winner')
    reference = receipt['run_id'] + '/trial/' + str(trial['trial_id'])
    matches = [r for r in candidates.snapshot(workflow) if r['origin_reference'] == reference
               and r['validation_evidence_current'] and r['artifact_sha256'] == digest(trial)
               and r['origin'] == c['origin'] and r['configuration_sha256'] == digest(c)]
    if len(matches) != 1:
        raise ValueError('Search winner is not current in candidate registry')
    queue = prepare_queue(prepared, roles, registry, protocol, c['task'],
                          [{'name': trial['model'], 'params': trial['parameters']}])
    return dict(queue=queue, candidate_id=matches[0]['candidate_id'], origin=c['origin'],
                origin_reference=reference, search_sha256=digest(report))


def run_search_handoff(records, prepared, roles, registry, protocol, candidates, workflow,
                       receipt, report, handoff, **callbacks):
    if handoff != prepare_search_handoff(prepared, roles, registry, protocol, candidates,
                                        workflow, receipt, report):
        raise ValueError('Stale or modified handoff')
    result = run_queue(records, prepared, roles, registry, protocol, handoff['queue'], **callbacks)
    if handoff != prepare_search_handoff(prepared, roles, registry, protocol, candidates,
                                        workflow, receipt, report):
        raise ValueError('Search handoff changed during training')
    result['handoff'] = deepcopy(handoff)
    return result


def prepare_manual_handoff(prepared, roles, registry, protocol, candidates, workflow, run):
    """Validate an explicit READY manual receipt without consuming its lifecycle."""
    from xtrust.application.candidate_registry import definitions
    c = run['configuration']
    channel = run['channel']
    if channel not in ('model', 'comparison') or run.get('origin', 'MANUAL') != 'MANUAL':
        raise ValueError('Manual validation receipt required')
    if c.get('feature_draft') is not None or c.get('feature_approval_id') is not None:
        raise ValueError('Feature-engineered queue is not supported')
    requests = ([{'name': c['model'], 'params': c['parameters']}] if channel == 'model'
                else [{'name': m['name'], 'params': m.get('params', {})} for m in c['models']])
    queue = prepare_queue(prepared, roles, registry, protocol, c['task'], requests)
    if (run['source_sha256'] != queue['source'] or run['configuration_sha256'] != digest(c)
            or any(c[k] != queue['plan'][k] for k in ('mode', 'k', 'seed', 'gap'))
            or c['pipeline_id'] != queue['pipeline_id'] or c['role_identity'] != roles.identity
            or c['split_id'] != protocol.split_id or c['validation_id'] != protocol.validation_id):
        raise ValueError('Manual receipt context mismatch')
    ids = [d['candidate_id'] for d in definitions(run)]
    rows = [r for r in candidates.snapshot(workflow) if r['run_id'] == run['run_id']]
    if (sorted(ids) != sorted(r['candidate_id'] for r in rows)
            or any(r['execution_state'] != 'READY' or not r['context_current']
                   or r['configuration_sha256'] != digest(c) for r in rows)):
        raise ValueError('Manual candidates are not current READY records')
    return dict(queue=queue, origin='MANUAL', run_id=run['run_id'], candidate_ids=ids,
                configuration_sha256=digest(c))


def begin_manual_handoff(prepared, roles, registry, protocol, candidates, workflow, run, handoff):
    """Reserve the attempt on the ledger-owning thread before dispatch."""
    if handoff != prepare_manual_handoff(prepared, roles, registry, protocol,
                                         candidates, workflow, run):
        raise ValueError('Stale or modified manual handoff')
    run = deepcopy(run)
    run['candidate_ids'] = handoff['candidate_ids'][:]
    channel = run['channel']
    candidates.queue(run, workflow)
    workflow.start(channel)
    revision = workflow.entries[channel].running
    try:
        candidates.start(run, workflow)
    except Exception:
        candidates.fail(run['run_id'])
        workflow.fail(channel)
        raise
    return dict(run=run, revision=revision)


def fail_manual_handoff(candidates, workflow, ticket, cancelled=False):
    run = ticket['run']
    candidates.fail(run['run_id'], cancelled=cancelled)
    if workflow.entries[run['channel']].running == ticket['revision']:
        workflow.fail(run['channel'], cancelled=cancelled)


def finish_manual_handoff(candidates, workflow, ticket, result):
    """Publish only on the ledger-owning thread, after worker completion."""
    from xtrust.application.scientific_audit import attach_artifact
    run = ticket['run']; channel = run['channel']
    entry = workflow.entries[channel]
    if entry.revision != ticket['revision'] or entry.running != ticket['revision']:
        raise ValueError('Stale manual training result')
    if result.get('outer_test_used') is not False or result.get('outer_validation_used') is not False:
        raise ValueError('Training result violates validation isolation')
    artifact = result['results'][0] if channel == 'model' else dict(kind='comparison', experiments=result['results'])
    receipt = attach_artifact(run, artifact, channel + '_report')
    candidates.finish(receipt, artifact)
    workflow.complete(channel)
    return dict(result=result, receipt=receipt, artifact=artifact)


def run_manual_handoff(records, prepared, roles, registry, protocol, candidates,
                       workflow, run, handoff, **callbacks):
    ticket = begin_manual_handoff(prepared, roles, registry, protocol, candidates, workflow, run, handoff)
    try:
        result = run_queue(records, prepared, roles, registry, protocol, handoff['queue'], **callbacks)
        return finish_manual_handoff(candidates, workflow, ticket, result)
    except Exception as exc:
        fail_manual_handoff(candidates, workflow, ticket, str(exc) == 'Training queue cancelled')
        raise
