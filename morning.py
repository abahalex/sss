import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.parse import urlsplit
import webbrowser
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
SOURCE = "Prayer Player"


def playlist(folder):
    prayer = folder / "prayer.mp4"
    if not prayer.is_file() or not prayer.stat().st_size:
        raise ValueError("Add media/prayer.mp4")
    songs = sorted(p for p in (folder / "music").glob("*")
                   if p.is_file() and p.suffix.lower() in {".mp4", ".mp3", ".wav", ".m4a"})
    if not songs or any(not p.stat().st_size for p in songs):
        raise ValueError("Add nonempty songs in media/music")
    return [prayer, *songs]


def check_target(obs, server):
    if obs.get_stream_status().output_active:
        raise RuntimeError("Stream already active")
    if obs.get_current_program_scene().current_program_scene_name != "Morning Prayer":
        raise RuntimeError("Select the Morning Prayer scene")
    if not obs.get_source_active(SOURCE).video_active:
        raise RuntimeError("Show Prayer Player")
    service = obs.get_stream_service_settings().stream_service_settings
    url = urlsplit(server)
    if (url.scheme not in ("rtmp", "rtmps") or not url.hostname or not service.get("key")
            or service.get("server") != server):
        raise RuntimeError("Check the TikTok server and key in OBS")


def play(obs, files, live):
    deadline = time.monotonic() + 3600
    action = lambda verb: obs.trigger_media_input_action(SOURCE, "OBS_WEBSOCKET_MEDIA_INPUT_ACTION_" + verb)
    action("STOP")
    try:
        if live:
            obs.start_stream()
            for _ in range(30):
                if obs.get_stream_status().output_active:
                    break
                time.sleep(1)
            else:
                raise TimeoutError("OBS failed to connect")
        for path in files:
            print("Playing", path.name, flush=True)
            obs.set_input_settings(SOURCE, {"is_local_file": True, "local_file": str(path),
                                            "looping": False}, True)
            action("RESTART")
            started = False
            limit = time.monotonic() + 15
            while time.monotonic() < deadline:
                time.sleep(0.5)
                if live and not obs.get_stream_status().output_active:
                    raise RuntimeError("Stream disconnected")
                state = obs.get_media_input_status(SOURCE).media_state
                if state == "OBS_MEDIA_STATE_PLAYING":
                    started = True
                elif state == "OBS_MEDIA_STATE_ENDED" and started:
                    break
                elif state == "OBS_MEDIA_STATE_ERROR" or time.monotonic() > limit:
                    raise RuntimeError("Playback interrupted")
            else:
                raise TimeoutError("One hour limit reached")
        if live:
            time.sleep(3)
    finally:
        try:
            if live:
                obs.stop_stream()
        finally:
            action("STOP")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["check", "rehearse", "live", "schedule"])
    mode = parser.parse_args().mode
    config = json.loads((ROOT / "local.json").read_text())
    files = playlist(Path(config["folder"]).expanduser().resolve())
    zone = None if config["timezone"] == "local" else ZoneInfo(config["timezone"])
    clock = datetime.strptime(config["time"], "%H:%M")
    if mode in ("schedule", "live") and config.get("enabled") is not True:
        raise ValueError("Enable only after rehearsal and checking broadcast rights")
    if mode == "schedule":
        command = subprocess.list2cmdline([sys.executable, str(Path(__file__).resolve()), "live"])
        if os.name != "nt":
            import shlex
            command = shlex.join([sys.executable, str(Path(__file__).resolve()), "live"])
        import shutil
        subprocess.run([shutil.which("openclaw") or "openclaw", "cron", "add", "--name", "Morning Prayer",
                        "--cron", f"{clock.minute} {clock.hour} * * *", *(["--tz", zone.key] if zone else []),
                        "--session", "isolated", "--timeout-seconds", "3800", "--no-deliver",
                        "--message", "Execute exactly once on the local host and wait for completion. "
                        "Do not retry or change settings. Run this command: " + command], check=True)
        return
    import obsws_python as ws
    obs = ws.ReqClient(host="127.0.0.1", port=4455, password=os.environ["OBS_PASSWORD"], timeout=8)
    check_target(obs, config["server"])
    print("OBS ready.", len(files), "files")
    if mode == "check":
        return
    if mode == "live":
        today = datetime.now(zone).date().isoformat()
        (ROOT / (today + ".lock")).touch(exist_ok=False)
        webbrowser.open("https://livecenter.tiktok.com/")
    play(obs, files, mode == "live")


if __name__ == "__main__":
    main()
