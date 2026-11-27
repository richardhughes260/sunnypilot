"""
Copyright (c) 2021-, Haibin Wen, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.
"""
import pytest

from openpilot.sunnypilot.selfdrive.controls.lib.blindspot_chime import COOLDOWN_S, CONFIRM_S, BlindspotChime


class TestBlindspotChime:
  def test_same_side_chimes_at_low_speed(self):
    # No engagement or auto lane change input. A crawl and a faster roll both chime.
    for _speed in (0.0, 4.5, 8.9):
      chime = BlindspotChime()
      assert not chime.update(True, False, True, False, 0.0, True)
      assert chime.update(True, False, True, False, CONFIRM_S, True)
  def test_right_side(self):
    chime = BlindspotChime()
    assert not chime.update(False, True, False, True, 0.0, True)
    assert chime.update(False, True, False, True, CONFIRM_S, True)
  def test_other_side_is_silent(self):
    chime = BlindspotChime()
    assert not chime.update(True, False, False, True, 1.0, True)
    assert not chime.update(False, True, True, False, 1.0, True)
  def test_hazards_are_ignored(self):
    chime = BlindspotChime()
    assert not chime.update(True, True, True, True, 1.0, True)
  def test_disabled_is_silent(self):
    chime = BlindspotChime()
    assert not chime.update(True, False, True, False, 1.0, False)
  def test_blinker_without_car_is_silent(self):
    chime = BlindspotChime()
    assert not chime.update(True, False, False, False, 1.0, True)
  def test_cooldown_and_rearm(self):
    chime = BlindspotChime()
    assert not chime.update(True, False, True, False, 0.0, True)
    assert chime.update(True, False, True, False, CONFIRM_S, True)
    assert not chime.update(True, False, True, False, CONFIRM_S + 1.0, True)
    assert not chime.update(True, False, True, False, CONFIRM_S + COOLDOWN_S - 0.05, True)
    assert chime.update(True, False, True, False, CONFIRM_S + COOLDOWN_S, True)
  def test_gap_restarts_confirmation(self):
    chime = BlindspotChime()
    assert not chime.update(True, False, True, False, 0.0, True)
    assert not chime.update(False, False, True, False, 0.1, True)
    restarted = 0.1
    assert not chime.update(True, False, True, False, restarted, True)
    assert not chime.update(True, False, True, False, restarted + CONFIRM_S - 0.05, True)
    assert chime.update(True, False, True, False, restarted + CONFIRM_S, True)
  def test_alert_does_not_outrank_safety_alerts(self):
    import importlib.util
    if importlib.util.find_spec("msgq") is None:
      pytest.skip("msgq is not importable")

    from cereal import car, custom, log
    from openpilot.selfdrive.selfdrived.events import EVENTS
    from openpilot.sunnypilot.selfdrive.selfdrived.events import EVENTS_SP
    from openpilot.sunnypilot.selfdrive.selfdrived.events_base import ET, Priority

    from openpilot.selfdrive.ui.soundd import MAX_VOLUME, playback_volume

    EventName = log.OnroadEvent.EventName
    EventNameSP = custom.OnroadEventSP.EventName
    AudibleAlert = car.CarControl.HUDControl.AudibleAlert
    alert = EVENTS_SP[EventNameSP.blindspotChime][ET.PERMANENT]
    assert alert.priority == Priority.LOWEST
    assert int(alert.audible_alert) == int(AudibleAlert.prompt)
    assert int(alert.alert_size) == int(log.SelfdriveState.AlertSize.none)
    # This base has no AudibleAlertSP, so soundd keys full scale on the alert type instead.
    chime_type = f"blindspotChime/{ET.PERMANENT}"
    assert playback_volume(chime_type, 0.05) == MAX_VOLUME
    assert playback_volume(chime_type, MAX_VOLUME) == MAX_VOLUME
    blocked = EVENTS[EventName.laneChangeBlocked][ET.WARNING]
    assert blocked.priority > alert.priority
    assert int(blocked.audible_alert) == int(AudibleAlert.prompt)
    assert playback_volume(f"laneChangeBlocked/{ET.WARNING}", 0.2) == 0.2
    assert playback_volume("", 0.2) == 0.2
