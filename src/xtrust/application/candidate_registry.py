"""Session-scoped candidate definitions and execution lifecycle.

Discovery is not approval. Existing executors retain scientific validation and
fit authority; this registry records submitted requests and terminal evidence.
No predictions, training records, fitted estimators or independent-test ranking
are stored. Candidate identity is distinct from attempt/run identity.
"""
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

from xtrust.application.provenance import canonical_json
from xtrust.application.unified_catalog import unified_specs
from xtrust.science.model_catalog import configuration
from xtrust.science.imbalance import split_parameters
from xtrust.science.cnn_catalog import sequence_config

EXECUTION_STATES = ("DRAFT","READY","QUEUED","TRAINING","TRAINED","EVALUATED","FAILED","CANCELLED","PRUNED")
VALIDITY_STATES = ("CURRENT","STALE")
ARENA_ROLES = ("UNRANKED","CHALLENGER","CHAMPION")
ORIGINS = ("MANUAL","HPO","AUTOML")

CHANNELS = frozenset(("model", "comparison", "cnn", "multi"))
MULTI_MODELS = {"multilabel": ("logistic", "tree", "rf", "extra", "mlp"),
                "multioutput_regression": ("ridge", "linear", "tree_reg", "rf", "extra", "mlp")}


def digest(value):
    h = hashlib.sha256()
    for part in json.JSONEncoder(ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).iterencode(value):
        h.update(part.encode("ascii"))
    return h.hexdigest()


def _definition(source, task, model, protocol, parameters, context, evaluation_scope):
    body = dict(schema="xtrust-model-candidate-v1", source_sha256=source, task=task,
                model=model, protocol=protocol, parameters=parameters, context=context,
                evaluation_scope=evaluation_scope)
    return dict(candidate_id=digest(body), **json.loads(canonical_json(body)))


def _definitions_for_run(run):
    """Derive normalized candidate definitions from an existing run receipt.

    Execution configuration stays on the provenance receipt. Origin, requested
    metric display and test confirmation are not estimator parameters.
    """
    channel = run["channel"]
    c = run["configuration"]
    source = run["source_sha256"]
    task = c["task"]
    if channel in ("model", "comparison"):
        models = [dict(name=c["model"], params=c["parameters"])] if channel == "model" else c["models"]
        context = {k: c[k] for k in ("role_identity", "validation_id", "split_id", "pipeline_id",
                                    "feature_approval_id", "mode", "k", "seed", "gap")}
        # The fit recipe is keyed by the approved snapshot, not draft whitespace.
        context["has_feature_draft"] = c.get("feature_draft") is not None
        available = {m["key"] for m in unified_specs(task) if m["protocol"] == "tabular"}
        if not models or len(models) > 32 or len({m["name"] for m in models}) != len(models):
            raise ValueError("Candidate batch requires 1–32 unique models")
        if channel == "comparison" and c["mode"] == "test":
            raise ValueError("Independent test cannot enter comparison")
        scope = ("independent_test" if c["mode"] == "test" else
                 "nested_outer_evaluation" if c["mode"] == "nested" else "validation")
        result = []
        for m in models:
            if m["name"] not in available:
                raise ValueError("Unknown tabular candidate")
            raw, imbalance = split_parameters(m.get("params", {}))
            params = dict(estimator=configuration(task, m["name"], raw), imbalance=imbalance)
            result.append(_definition(source, task, m["name"], "tabular", params, context, scope))
        return result
    if channel == "cnn":
        params = sequence_config(task, c["parameters"])
        context = {k:c[k] for k in ("role_identity","target","features","timestamp","group",
                                    "seed","train_pct","validation_pct")}
        # Sequence engine currently reports the held-out chronological test.
        # The flattened baselines are distinct from tabular registry engines.
        scope = "independent_test"
        models = [("cnn", params)]
        if c["arena"]:
            windows = {k: params[k] for k in ("length","horizon","window_stride","embargo")}
            models += [
                ("dnn", dict(**windows, estimator=dict(layers=1,width=16,activation="relu",
                    optimizer="Adam",dropout=0.,learning_rate=.001,l1=0.,l2=0.,
                    epochs=params["params"]["epochs"],batch_size=32))),
                ("linear", dict(**windows, estimator=("standard_scaler+logistic(max_iter=1000)" if task=="classification" else "standard_scaler+ridge"))),
                ("random_forest", dict(**windows, estimator=dict(n_estimators=50,n_jobs=1))),
            ]
        return [_definition(source, task, name, "sequence" if name=="cnn" else "sequence_flattened",
                            p, context, scope) for name,p in models]
    if channel == "multi":
        model=c["model"]
        if model not in MULTI_MODELS.get(task, ()):
            raise ValueError("Unsupported multi-target candidate")
        context={k:c[k] for k in ("role_identity","features","targets","seed","protected")}
        context["split"]="random_holdout_75_25"
        base="classification" if task=="multilabel" else "regression"
        return [_definition(source, task, model, "multi_target",
                            dict(estimator=configuration(base, model, {})), context, "exploratory")]
    raise ValueError("Unsupported candidate execution channel")


def definitions(run):
    origin=run.get("origin","MANUAL")
    reference=run.get("origin_reference")
    if origin not in ORIGINS:
        raise ValueError("Unknown candidate origin")
    if origin=="MANUAL":
        if reference is not None:raise ValueError("Manual origin cannot claim a search reference")
    elif not isinstance(reference,str) or not reference.strip() or len(reference)>256:
        raise ValueError("Search candidate requires a bounded origin reference")
    entries=[]
    for d in _definitions_for_run(run):
        if origin!="MANUAL" and d["evaluation_scope"]!="validation":
            raise ValueError("Search origins cannot access independent test or exploratory evaluation")
        body={k:v for k,v in d.items() if k!="candidate_id"}
        body.update(origin=origin,origin_reference=reference)
        entries.append(dict(candidate_id=digest(body),**body))
    return entries


@dataclass
class Attempt:
    candidate_id: str
    run_id: str
    channel: str
    revision: int
    configuration_sha256: str
    created_utc: str
    execution_state: str = "DRAFT"
    arena_role: str = "UNRANKED"
    events: list = field(default_factory=list)
    arena_events: list = field(default_factory=list)
    artifact_sha256: str | None = None
    experiment_id: str | None = None


class CandidateRegistry:
    def __init__(self):
        self._definitions = {}
        self._attempts = {}

    def reset(self):
        if any(a.execution_state in ("QUEUED","TRAINING","TRAINED") for a in self._attempts.values()):
            raise RuntimeError("Cannot reset active candidate registry")
        self._definitions.clear()
        self._attempts.clear()

    def prepare(self, run):
        """Validate all definitions before starting any attempt."""
        if digest(run["configuration"]) != run["configuration_sha256"]:
            raise ValueError("Candidate request configuration mismatch")
        entries=definitions(run)
        if any(a.run_id==run["run_id"] for a in self._attempts.values()):
            raise ValueError("Duplicate candidate run")
        return entries

    @staticmethod
    def _transition(a, state):
        a.execution_state=state
        a.events.append(dict(state=state,utc=datetime.now(timezone.utc).isoformat()))

    def register_draft(self, run, workflow):
        """Future selection/search producers can register audited drafts here.

        This records intent only. No estimator may execute without the existing
        approved training gateway. Search origins are validation-only.
        """
        entries=self.prepare(run)
        revision=workflow.entries[run["channel"]].revision
        for d in entries:
            cid=d["candidate_id"]
            self._definitions.setdefault(cid,canonical_json(d))
            a=Attempt(cid,run["run_id"],run["channel"],revision,
                      run["configuration_sha256"],run["created_utc"])
            self._transition(a,"DRAFT")
            self._attempts[(a.run_id,cid)]=a
        return [d["candidate_id"] for d in entries]

    def _group(self, run_id):
        return [a for a in self._attempts.values() if a.run_id==run_id]

    def _advance(self, run, workflow, old, new, *, starting=False):
        group=self._group(run["run_id"])
        expected=definitions(run)
        if (not group or [a.candidate_id for a in group]!=[d["candidate_id"] for d in expected]
                or digest(run["configuration"])!=run["configuration_sha256"]
                or any(a.execution_state!=old or a.channel!=run["channel"]
                       or a.configuration_sha256!=run["configuration_sha256"] for a in group)):
            raise ValueError("Invalid candidate lifecycle transition")
        entry=workflow.entries[run["channel"]]
        if starting:
            if entry.running!=entry.revision or any(a.revision+1!=entry.running for a in group):
                raise ValueError("Candidate start revision mismatch")
        elif entry.running is not None or any(a.revision!=entry.revision for a in group):
            raise ValueError("Stale candidate draft; approve again")
        for a in group:
            if starting:a.revision=entry.running
            self._transition(a,new)

    def ready(self, run, workflow):
        """Call only after external role, pipeline and protocol preflight."""
        self._advance(run,workflow,"DRAFT","READY")

    def queue(self, run, workflow):
        self._advance(run,workflow,"READY","QUEUED")

    def start(self, run, workflow):
        self._advance(run,workflow,"QUEUED","TRAINING",starting=True)

    def _active(self, run_id):
        return [a for a in self._group(run_id) if a.execution_state=="TRAINING"]

    def finish(self, run, artifact):
        """Validate result inventory and identity before publishing any completion.

        A shared artifact receipt is appropriate for an atomic comparison/arena
        group; each tabular member additionally records its own experiment ID.
        """
        active=self._active(run["run_id"])
        if not active:
            raise ValueError("No active candidate attempt")
        defs=[json.loads(self._definitions[a.candidate_id]) for a in active]
        channel=run["channel"]
        receipt=run.get("artifact_sha256")
        if ([a.candidate_id for a in active]!=[d["candidate_id"] for d in definitions(run)]
                or run.get("candidate_ids")!=[a.candidate_id for a in active]
                or digest(run["configuration"])!=run["configuration_sha256"]
                or not receipt or receipt != digest(artifact)
                or any(a.channel!=channel or a.configuration_sha256!=run["configuration_sha256"] for a in active)):
            raise ValueError("Candidate artifact/provenance mismatch")
        ids=[None]*len(active)
        if channel in ("model","comparison"):
            experiments=[artifact] if channel=="model" else artifact["experiments"]
            if len(experiments)!=len(active) or (channel=="comparison" and artifact.get("kind")!="comparison"):
                raise ValueError("Candidate result inventory mismatch")
            for i,(d,r) in enumerate(zip(defs,experiments)):
                c=d["context"]
                if (r.get("model")!=d["model"] or r.get("task")!=d["task"]
                        or r.get("source_sha256")!=d["source_sha256"]
                        or r.get("mode")!=c["mode"] or r.get("seed")!=c["seed"]
                        or r.get("split_id")!=c["split_id"] or r.get("validation_id")!=c["validation_id"]
                        or not r.get("id")):
                    raise ValueError("Candidate experiment identity mismatch")
                actual=r.get("configured_parameters",r.get("model_parameters"))
                if actual is not None and actual!=d["parameters"]["estimator"]:
                    raise ValueError("Candidate estimator parameters mismatch")
                if r.get("imbalance_configuration",d["parameters"]["imbalance"])!=d["parameters"]["imbalance"]:
                    raise ValueError("Candidate imbalance configuration mismatch")
                ids[i]=r["id"]
            if len(set(ids))!=len(ids):
                raise ValueError("Duplicate candidate experiment ID")
        elif channel=="cnn":
            m=artifact["manifest"]
            expected=[d["model"] for d in defs]
            actual=m.get("models",[m.get("model")])
            if (actual!=expected or m.get("task")!=defs[0]["task"]
                    or m.get("seed")!=defs[0]["context"]["seed"] or not artifact.get("folds")):
                raise ValueError("Sequence candidate result mismatch")
            for f in artifact["folds"]:
                if len(defs)>1 and set(f["metrics"])!=set(expected):
                    raise ValueError("Incomplete sequence Arena group")
        elif channel=="multi":
            d=defs[0]
            if (artifact.get("task")!=d["task"] or artifact.get("model")!=d["model"]
                    or artifact.get("seed")!=d["context"]["seed"]
                    or artifact.get("features")!=d["context"]["features"]
                    or artifact.get("targets")!=d["context"]["targets"]
                    or artifact.get("validation_mode")!="random_holdout_75_25"):
                raise ValueError("Multi-target candidate result mismatch")
        for a,experiment_id in zip(active,ids):
            # Existing engines atomically return fit + evaluation; record both
            # transitions only after a verified complete report.
            self._transition(a,"TRAINED")
            a.artifact_sha256=receipt;a.experiment_id=experiment_id
            self._transition(a,"EVALUATED")

    def record_search(self, run, report, workflow):
        """Atomically ingest verified terminal trial receipts after the worker.
        Events are recorded on publication, not fabricated live timestamps.
        The search channel is independent of manual model/comparison runs.
        """
        from xtrust.application.model_search import _pool, OBJECTIVES
        from collections import Counter
        import math
        import statistics
        c=run["configuration"]
        e=workflow.entries["search"]
        if (run["channel"]!="search" or e.running!=e.revision
                or digest(c)!=run["configuration_sha256"] or digest(report)!=run.get("artifact_sha256")
                or report.get("configuration")!=c or report.get("schema")!="xtrust-search-report-v1"
                or report.get("outer_test_used") is not False or report.get("outer_validation_used") is not False
                or c["mode"] in ("test","holdout","nested") or c["origin"] not in ("HPO","AUTOML")
                or any(a.run_id==run["run_id"] for a in self._attempts.values())):
            raise ValueError("Search receipt identity or freshness mismatch")
        pools={n:{digest(p) for p in _pool(c["task"],n,s)} for n,s in c["spaces"].items()}
        trials=report["trials"]
        if not 1<=len(trials)<=c["planned_trials"] or report["counts"]!=dict(Counter(t["status"] for t in trials)):
            raise ValueError("Search inventory mismatch")
        staged=[];seen=set();complete=[];experiment_ids=set()
        context={k:c[k] for k in ("role_identity","validation_id","split_id","pipeline_id","mode","k","seed","gap")}
        context.update(feature_approval_id=None,has_feature_draft=False)
        for i,t in enumerate(trials,1):
            name=t["model"];params=t["parameters"];key=digest(params);state=t["status"]
            if (t["trial_id"]!=i or key not in pools.get(name,set()) or (name,key) in seen
                    or state not in ("COMPLETE","FAILED","PRUNED") or type(t.get("preflight_passed")) is not bool
                    or (state!="FAILED" and not t["preflight_passed"])):
                raise ValueError("Invalid trial inventory")
            seen.add((name,key))
            values=t["fold_scores"]
            if len(values)>c["folds"] or any(type(v) not in (int,float) or not math.isfinite(v) for v in values):
                raise ValueError("Invalid trial fold evidence")
            if state=="COMPLETE":
                if (len(values)!=c["folds"] or t["score"]!=statistics.mean(values)
                        or t.get("membership_sha256")!=c["membership_sha256"] or t.get("fold_mean",{}).get(c["objective"])!=t["score"]
                        or not t.get("experiment_id") or t["experiment_id"] in experiment_ids
                        or not isinstance(t.get("experiment_sha256"),str) or len(t["experiment_sha256"])!=64):
                    raise ValueError("Invalid completed trial evidence")
                experiment_ids.add(t["experiment_id"]);complete.append(t)
            elif t["score"] is not None or not t.get("reason") or t.get("experiment_id"):
                raise ValueError("Incomplete trial cannot claim a score")
            raw,imb=split_parameters(params)
            d=_definition(run["source_sha256"],c["task"],name,"tabular",
                          dict(estimator=configuration(c["task"],name,raw),imbalance=imb),context,"validation")
            body={k:v for k,v in d.items() if k!="candidate_id"}
            body.update(origin=c["origin"],origin_reference=run["run_id"]+"/trial/"+str(i))
            d=dict(candidate_id=digest(body),**body)
            staged.append((d,t))
        sign=1 if OBJECTIVES[c["task"]][c["objective"]]=="min" else -1
        ranking=[t["trial_id"] for t in sorted(complete,key=lambda t:(sign*t["score"],t["trial_id"]))]
        if report["ranking"]!=ranking or report["best_trial"]!=(ranking[0] if ranking else None) or report["status"]!=("COMPLETE" if ranking else "NO_VALID_TRIAL"):
            raise ValueError("Search ranking mismatch")
        for d,t in staged:
            cid=d["candidate_id"]
            a=Attempt(cid,run["run_id"],"search",e.running,run["configuration_sha256"],run["created_utc"])
            self._transition(a,"DRAFT")
            if t["preflight_passed"]:
                for state in ("READY","QUEUED","TRAINING"):self._transition(a,state)
            if t["status"]=="COMPLETE":
                self._transition(a,"TRAINED");a.artifact_sha256=digest(t);a.experiment_id=t["experiment_id"]
                self._transition(a,"EVALUATED")
            else:
                self._transition(a,t["status"])
            self._definitions.setdefault(cid,canonical_json(d));self._attempts[(a.run_id,cid)]=a
        return [d["candidate_id"] for d,_ in staged]

    def fail(self, run_id, cancelled=False):
        for a in self._group(run_id):
            if a.execution_state in ("DRAFT","READY","QUEUED","TRAINING","TRAINED"):
                self._transition(a,"CANCELLED" if cancelled else "FAILED")

    def snapshot(self, workflow):
        rows=[]
        for a in reversed(list(self._attempts.values())):
            d=json.loads(self._definitions[a.candidate_id])
            e=workflow.entries[a.channel]
            validity="CURRENT" if e.revision==a.revision else "STALE"
            if a.execution_state=="EVALUATED" and not (e.result==a.revision and workflow.current(a.channel)):
                validity="STALE"
            status=validity if a.execution_state=="EVALUATED" else ("RUNNING" if a.execution_state=="TRAINING" else a.execution_state)
            # Current validation evidence is only a prerequisite for later selection,
            # not a claim of comparability, selection or fitted model availability.
            rows.append(dict(**d,run_id=a.run_id,channel=a.channel,revision=a.revision,
                configuration_sha256=a.configuration_sha256,created_utc=a.created_utc,
                status=status,execution_state=a.execution_state,validity_state=validity,arena_role=a.arena_role,
                lifecycle_events=json.loads(canonical_json(a.events)),arena_events=json.loads(canonical_json(a.arena_events)),
                context_current=validity=="CURRENT",
                artifact_sha256=a.artifact_sha256,experiment_id=a.experiment_id,
                validation_evidence_current=status=="CURRENT" and d["evaluation_scope"]=="validation"))
        return rows

    def assign_arena_roles(self, workflow, run_id, roles, decision_id):
        """Explicit downstream Arena decision; do not rank or infer a champion.

        Only members of one verified, current validation comparison may be
        assigned. Later Arena policy can broaden comparability with evidence.
        Each role change is recorded independently of execution history.
        """
        group=self._group(run_id)
        if not isinstance(decision_id,str) or not decision_id.strip() or len(decision_id)>256:
            raise ValueError("Arena decision identity required")
        if (len(group)<2 or any(a.channel!="comparison" for a in group)
                or set(roles)!={a.candidate_id for a in group}
                or any(v not in ARENA_ROLES for v in roles.values())
                or sum(v=="CHAMPION" for v in roles.values())>1):
            raise ValueError("Invalid Arena role assignment")
        rows={r["candidate_id"]:r for r in self.snapshot(workflow) if r["run_id"]==run_id}
        if not all(r["validation_evidence_current"] for r in rows.values()):
            raise ValueError("Arena assignment requires current comparable validation evidence")
        for a in group:
            role=roles[a.candidate_id]
            if role!=a.arena_role:
                a.arena_events.append(dict(before=a.arena_role,after=role,decision_id=decision_id,
                                           utc=datetime.now(timezone.utc).isoformat()))
                a.arena_role=role

    def export(self, workflow, path):
        rows=self.snapshot(workflow)
        if not rows:
            raise ValueError("No registered candidates")
        payload=dict(schema="xtrust-candidate-registry-v1", candidates=rows,
                     limitations=["Session metadata only; no fitted models or raw rows.",
                                  "Validation evidence is not an automatic selection or comparability decision."])
        with Path(path).open("x",encoding="utf-8") as stream:
            stream.write(json.dumps(payload,ensure_ascii=False,allow_nan=False,indent=2)+"\n")
