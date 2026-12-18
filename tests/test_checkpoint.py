import json
import subprocess
import pytest
from xtrust.infrastructure.checkpoint import git, validate, inventory
from xtrust.infrastructure.integrity import sha256

@pytest.fixture
def checkpoint(tmp_path):
    root = tmp_path / 'repo'; root.mkdir()
    subprocess.run(['git','init','-q',str(root)],check=True)
    (root/'source.txt').write_text('source')
    git(root,'add','source.txt')
    git(root,'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','fixture')
    artifact = tmp_path/'artifact.zip'; artifact.write_bytes(b'fixture')
    manifest = tmp_path/'checkpoint.json'
    record = dict(git_sha=git(root,'rev-parse','HEAD'),tree_sha=git(root,'rev-parse','HEAD^{tree}'),artifacts={'artifact.zip':sha256(artifact)})
    manifest.write_text(json.dumps(record))
    return root, manifest, tmp_path, record

def test_valid(checkpoint):
    root, manifest, artifacts, _ = checkpoint
    validate(root, manifest, artifacts)
    assert inventory(root,['source.txt']) == {'source.txt':sha256(root/'source.txt')}

@pytest.mark.parametrize('key',['git_sha','tree_sha'])
def test_identity(checkpoint,key):
    root, manifest, artifacts, record = checkpoint
    record[key]='0'*40; manifest.write_text(json.dumps(record))
    with pytest.raises(ValueError,match='mismatch'): validate(root,manifest,artifacts)

def test_dirty(checkpoint):
    root, manifest, artifacts, _ = checkpoint
    (root/'source.txt').write_text('changed')
    with pytest.raises(ValueError,match='Dirty'): validate(root,manifest,artifacts)

def test_tamper(checkpoint):
    root, manifest, artifacts, _ = checkpoint
    (artifacts/'artifact.zip').write_bytes(b'changed')
    with pytest.raises(ValueError,match='Hash mismatch'): validate(root,manifest,artifacts)
