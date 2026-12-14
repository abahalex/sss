# Morning Prayer • 6:30 AM daily

OpenClaw schedules a desktop command. The command opens TikTok LIVE Center and controls OBS over localhost. OBS sends a prerecorded prayer followed by gospel music to your configured TikTok streaming destination. The schedule uses the gateway computer’s clock by default. **Broadcasting starts disabled.**

## Prepare the desktop

1. Use a computer with Python 3.10+, OpenClaw and OBS Studio 30+. Keep it awake, signed in and connected. Run the OpenClaw gateway as the same desktop user with local command execution available. Hosted GitHub runners cannot access your desktop media.
2. Confirm TikTok allows encoder streaming for your account and the planned prerecorded format. Some accounts need a fresh key or a manual LIVE step each session. In those cases use supervised starts. Identify recorded content clearly, monitor the LIVE and follow TikTok’s current LIVE rules.
3. Put your video in **Desktop/gospel/prayer.mp4**. Put gospel files in **Desktop/gospel/music/** named 01.mp3, 02.mp3 and so on. MP4, MP3, WAV and M4A are accepted. Keep the total below an hour. Use files you have permission to broadcast. Spotify offline tracks cannot be used. Keep all media outside the repository.
4. Create a dedicated OBS profile and scene collection. Under Stream choose Custom and enter the TikTok server and key privately. Disable desktop and microphone capture. Set a vertical 720 × 1280 canvas. Select a scene called **Morning Prayer** with a background image for audio tracks and a visible Media Source named **Prayer Player** above it. Choose prayer.mp4, fit it to the canvas, turn off looping and enable clearing the source when playback ends. Check the audio mixer.
5. In OBS Tools enable WebSocket on port 4455 with authentication. Set OBS_PASSWORD in the local environment inherited by both your terminal and the OpenClaw gateway. Restart the gateway after setting it. Never commit secrets. Sign into TikTok in your default browser.
6. Download or clone this project. Copy example.json to local.json. Set server to the exact TikTok server URL from OBS, excluding the key. Change folder if Desktop is redirected. Use forward slashes on Windows. Leave timezone as local for a gateway on this desktop or enter an IANA time zone.

## Rehearse first

From the project directory run these commands using the same Python environment.

```
python -m pip install -r requirements.txt
python morning.py check
python morning.py rehearse
```

Check verifies file presence, scene and OBS configuration. Rehearsal plays the files in OBS without starting a stream. Watch the whole sequence and check audio and framing. Do not rehearse while recording or using a virtual camera.

## Activate once

After verifying your destination, account permissions and media, change enabled to true in local.json. Run the following once.

```
python morning.py schedule
openclaw cron list
```

Check for one Morning Prayer job at 06:30. OpenClaw runs an isolated agent with a local command. Execution depends on model availability and host permissions. Supervise the first scheduled run. The live command starts broadcasting immediately when invoked. A dated lock prevents another attempt that day even after failure. Inspect OBS before clearing a lock. The script requests stop on completion, playback error or the one-hour limit. If the process or connection fails, manually stop OBS and verify the LIVE has ended in TikTok.

Disable future runs by setting enabled to false and running `openclaw cron disable JOB_ID` with the ID from cron list. Stop an active show directly in OBS.

Run `python -m unittest -v` for offline tests with simulated OBS responses.
