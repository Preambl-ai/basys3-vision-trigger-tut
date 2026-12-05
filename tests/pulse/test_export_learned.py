import hashlib
import json

import numpy as np
import pytest

from pulse import export_learned
from pulse.features import FeatureSpec
from pulse.models import portable_scores


def test_export_uses_only_training_and_preserves_numeric_weights(tmp_path, monkeypatch):
    manifest = tmp_path/'manifest'; manifest.mkdir()
    (manifest/'summary.json').write_text('{}', encoding='utf-8')
    w=np.zeros((8,1)); w[0,0]=1
    model={'schema':1,'feature_names':list(FeatureSpec().names),'mean':[0.]*8,'scale':[1.]*8,
           'layers':[{'weights':w.tolist(),'bias':[0.],'activation':'linear'}]}
    frozen={'manifest_summary_sha256':hashlib.sha256((manifest/'summary.json').read_bytes()).hexdigest(),
            'models':[{'id':'fixed','preferred':True,'model':model,'primary_threshold':.5,'budget_threshold':.6}]}
    path=tmp_path/'frozen.json'; path.write_text(json.dumps(frozen),encoding='utf-8')
    t=np.arange(400)
    x=np.array([np.where(t>=200,a*np.exp(-np.maximum(t-200,0)/tau),0) for tau in (40,8) for a in (1.,2.,3.)])
    def loader(data,manifest,split):
        assert split=='train'
        return x,np.array([0,0,0,1,1,1])
    monkeypatch.setattr(export_learned,'load_checked_split',loader)
    package,vectors=export_learned.export_package(path,tmp_path,manifest,tmp_path/'export')
    stored=json.loads((tmp_path/'export/preferred-model.json').read_bytes())
    f=np.array([v['features'] for v in vectors['vectors']])
    np.testing.assert_array_equal(portable_scores(f,stored['model']),[v['expected_logit'] for v in vectors['vectors']])
    assert stored==package and len(vectors['vectors'])==6
    with pytest.raises(ValueError,match='already exists'):
        export_learned.export_package(path,tmp_path,manifest,tmp_path/'export')


def test_bad_manifest_prevents_export_data_access(tmp_path,monkeypatch):
    manifest=tmp_path/'manifest'; manifest.mkdir()
    (manifest/'summary.json').write_text('{}',encoding='utf-8')
    path=tmp_path/'frozen.json'; path.write_text(json.dumps({'manifest_summary_sha256':'wrong'}),encoding='utf-8')
    monkeypatch.setattr(export_learned,'load_checked_split',lambda *a:pytest.fail('data accessed'))
    with pytest.raises(ValueError,match='Manifest differs'):
        export_learned.export_package(path,tmp_path,manifest,tmp_path/'export')
