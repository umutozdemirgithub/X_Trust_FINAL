"""Discovery catalog; execution protocols remain deliberately separate."""
from xtrust.science.model_catalog import models
from xtrust.science.cnn_catalog import sequence_specs


def unified_specs(task):
    entries = [dict(m, family='deep' if m['key']=='dnn' else 'classical', protocol='tabular') for m in models(task)]
    entries.extend(dict(m, family='deep', protocol='sequence') for m in sequence_specs(task))
    from xtrust.application.model_selection import catalog_metadata
    return [dict(m, **catalog_metadata(m['key'],task)) for m in entries]
