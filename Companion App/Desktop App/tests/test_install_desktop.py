import sys
from pathlib import Path

import pytest

import InstallDesktop


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux desktop installer")
@pytest.mark.parametrize("shared_launcher", [False, True])
def test_reinstall_keeps_history_and_other_launchers(tmp_path, monkeypatch, shared_launcher):
    data = tmp_path / "User Data"
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(data))
    monkeypatch.setattr(InstallDesktop, "__file__", str(tmp_path / "InstallDesktop.py"))
    monkeypatch.setattr(InstallDesktop.shutil, "which", lambda name: None)

    source = tmp_path / "dist" / "Verdyra"
    icon = tmp_path / "assets" / "AppIcon-256.png"
    history = data / "HydroponicsControlApp" / "Readings.sqlite3"
    viewer = data / "applications" / "com.appveyor.flet.desktop"
    for path in (source, icon, history, viewer):
        path.parent.mkdir(parents=True)
    source.write_bytes(b"old")
    icon.write_bytes(b"icon")
    history.write_bytes(b"readings")
    if shared_launcher:
        viewer.write_text("Name=Another app\nExec=another\n")

    def run(*args):
        monkeypatch.setattr(sys, "argv", ["InstallDesktop.py", *args])
        InstallDesktop.main()

    run()
    launcher = viewer.with_name("Verdyra.desktop") if shared_launcher else viewer
    installed = data / "Verdyra" / source.name
    assert installed.stat().st_mode & 0o111
    shortcut = Path.home() / "Desktop" / launcher.name
    shortcut.parent.mkdir()
    shortcut.write_bytes(launcher.read_bytes())
    run("--uninstall")
    run("--uninstall")
    assert not installed.parent.exists() and not launcher.exists() and not shortcut.exists()
    source.write_bytes(b"new")
    run()
    assert installed.read_bytes() == b"new"
    assert f'Exec="{installed}"' in launcher.read_text()
    assert history.read_bytes() == b"readings"
    if shared_launcher:
        assert viewer.read_text() == "Name=Another app\nExec=another\n"


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux desktop installer")
def test_upgrade_replaces_only_owned_shortcuts(tmp_path, monkeypatch):
    data = tmp_path / "data"
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(data))
    monkeypatch.setattr(InstallDesktop, "__file__", str(tmp_path / "InstallDesktop.py"))
    monkeypatch.setattr(InstallDesktop.shutil, "which", lambda name: None)
    monkeypatch.setattr(sys, "argv", ["InstallDesktop.py"])
    launcher = data / "applications" / "com.appveyor.flet.desktop"
    old = data / "HydroponicsControl" / "HydroponicsControl"
    unrelated = launcher.with_name("HydroponicsControl.desktop")
    source = tmp_path / "dist" / "Verdyra"
    icon = tmp_path / "assets" / "AppIcon-256.png"
    for path in (source, icon, launcher):
        path.parent.mkdir(parents=True)
        path.write_bytes(b"stub")
    launcher.write_text(f'Name=Hydroponics Control\nExec="{old}"\n')
    unrelated.write_text("Name=Other\nExec=other\n")
    InstallDesktop.main()
    assert "Name=Verdyra\n" in launcher.read_text()
    assert unrelated.read_text() == "Name=Other\nExec=other\n"
