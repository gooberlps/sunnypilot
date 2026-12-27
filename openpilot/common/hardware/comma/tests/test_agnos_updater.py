import json
import os
import requests

from openpilot.common.basedir import BASEDIR
from openpilot.common.hardware.comma.agnos import manifest_for_device
from openpilot.common.test import OpenpilotTestCase

TEST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(TEST_DIR, "../agnos.json")
TICI_MANIFEST = os.path.join(BASEDIR, "openpilot/system/hardware/tici/agnos.json")


class TestAgnosUpdater(OpenpilotTestCase):

  def test_manifest(self):
    with open(MANIFEST) as f:
      m = json.load(f)

    for img in m:
      r = requests.head(img['url'], timeout=10, allow_redirects=True)
      r.raise_for_status()
      assert r.headers['Content-Type'] == "application/x-xz"
      if not img['sparse']:
        assert img['hash'] == img['hash_raw']

  def test_tici_manifest_is_c3_specific(self):
    with open(MANIFEST) as f:
      comma = json.load(f)
    with open(TICI_MANIFEST) as f:
      tici = json.load(f)

    comma_boot = next(p for p in comma if p['name'] == 'boot')
    tici_boot = next(p for p in tici if p['name'] == 'boot')
    comma_system = next(p for p in comma if p['name'] == 'system')
    tici_system = next(p for p in tici if p['name'] == 'system')

    # comma 3 must not share the comma 3X/4 kernel or rootfs
    assert tici_boot['hash'] != comma_boot['hash']
    assert tici_system['hash_raw'] != comma_system['hash_raw']
    assert 'AGNOS-20.8-C3' in tici_boot['url']
    assert 'AGNOS-20.8-C3' in tici_system['url']
    assert tici_boot['hash'] == "1d61940b401b08162c4eb529aa3d97847952ad4433f4f8daba49c4ff0c578f62"
    assert tici_system['hash_raw'] == "80a2de40cc825c49c010b215b0968caba983b19bd0fab80631072a08a2f855da"
    assert tici_system['sparse'] is False
    assert tici_system['hash'] == tici_system['hash_raw']
    assert not os.path.islink(TICI_MANIFEST)

    for img in tici:
      r = requests.head(img['url'], timeout=10, allow_redirects=True)
      r.raise_for_status()
      if not img['sparse']:
        assert img['hash'] == img['hash_raw']

  def test_tici_never_uses_comma_manifest(self, mocker):
    mocker.patch("openpilot.common.hardware.comma.agnos.get_device_type", return_value="tici")
    selected = manifest_for_device(MANIFEST)
    assert os.path.realpath(selected) == os.path.realpath(TICI_MANIFEST)

  def test_tizi_refuses_tici_manifest(self, mocker):
    mocker.patch("openpilot.common.hardware.comma.agnos.get_device_type", return_value="tizi")
    try:
      manifest_for_device(TICI_MANIFEST)
      raise AssertionError("comma 3X should refuse the comma 3 AGNOS manifest")
    except RuntimeError as e:
      assert "comma three" in str(e)
