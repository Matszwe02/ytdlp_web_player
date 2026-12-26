import os
import psutil
import shutil
import subprocess
import sys
import time
from threading import Thread
from external import External
from dotenv import load_dotenv

if sys.argv[1:3] == ['-m', 'pip']:
    from pip._internal.cli.main import main
    from pip._vendor.distlib import resources
    resources.register_finder(resources.__loader__, resources.ResourceFinder)
    sys.exit(main(sys.argv[3:]))

os.chdir(os.path.dirname(__file__))

print('Loading configuration from environment, env file and command line arguments')

load_dotenv()

for arg in sys.argv[1:]:
    if arg.startswith('-') and '=' in arg:
        key, value = arg.split('=', 1)
        os.environ[key.upper().lstrip('-').replace('-', '_')] = value

app_title = os.environ.get('APP_TITLE', 'YT-DLP Player')
theme_color = os.environ.get('THEME_COLOR', '#ff7300')
generate_sprite_below = int(os.environ.get('GENERATE_SPRITE_BELOW', '1800'))
max_video_age = int(os.environ.get('MAX_VIDEO_AGE', '3600'))
max_video_duration = int(os.environ.get('MAX_VIDEO_DURATION', '36000'))
default_quality = int(os.environ.get('DEFAULT_QUALITY', '720'))
max_quality = int(os.environ.get('MAX_QUALITY', '2160'))
codec_preference = [c.lower() for c in (os.environ.get('CODEC_PREFERENCE') or 'av01,vp9,opus').split(',') if c != '']
autoplay = (os.environ.get('AUTOPLAY', 'False')).lower() == 'true'
min_live_buffer = float(os.environ.get('MIN_LIVE_BUFFER', '1'))
always_transcode = (os.environ.get('ALWAYS_TRANSCODE', 'False')).lower() == 'true'
disable_transcoding = os.environ.get('DISABLE_TRANSCODING', 'False').lower() == 'true'
max_processes = int(os.environ.get('MAX_PROCESSES', '5'))
autoskip_sb_segments = [seg for seg in (os.environ.get('AUTOSKIP_SB_SEGMENTS') or '').split(',') if seg != '']
cookies_only_on_failure = (os.environ.get('COOKIES_ONLY_ON_FAILURE', 'True')).lower() == 'true'
amoled_bg = os.environ.get('AMOLED_BG', 'False').lower() == 'true'
playlist_support = os.environ.get('PLAYLIST_SUPPORT', 'True').lower() == 'true'
auto_bg_playback = os.environ.get('AUTO_BG_PLAYBACK', 'True').lower() == 'true'
audio_visualizer = os.environ.get('AUDIO_VISUALIZER', 'False').lower() == 'true'
data_path = os.path.abspath(os.environ.get('DATA_PATH', './data'))
proxies = [proxy for proxy in (os.environ.get('PROXIES') or 'local').split(',') if proxy != '']
impersonate_browser = os.environ.get('IMPERSONATE_BROWSER', 'chrome')
port = int(os.environ.get('PORT', '5000'))
publish_with_cloudflare = (os.environ.get('PUBLISH_WITH_CLOUDFLARE', 'False')).lower() == 'true'
linked_pid = int(os.environ.get('LINKED_PID', '0'))

deprecated_env = ['DOWNLOAD_PATH', 'PROXY']

hls_duration = 5
hls_audio_duration = 10


os.makedirs(data_path, exist_ok=True)
print(f'Data path: {data_path}')
ffmpeg = None if disable_transcoding else External.download_ffmpeg()
if not ffmpeg and not disable_transcoding:
    raise RuntimeError("FFMPEG can not be detected nor installed in your system. Install FFMPEG or disable transcoding.")

js_runtime = External.download_deno()

ydl_global_opts = {'ffmpeg_location': ffmpeg, "noplaylist": True, 'playlistend': 0, "remote_components": ["ejs:github"], "concurrent_fragment_downloads": 2}
if js_runtime and 'deno' not in subprocess.check_output([js_runtime, '--version']).decode(): ydl_global_opts["js_runtimes"] = {"node": {}}
if impersonate_browser: ydl_global_opts["impersonate"] = impersonate_browser

app_version = External.get_app_version()



def ytdlp_download():
    while True:
        print(f"Running periodic yt-dlp update")
        External.download_ytdlp()
        time.sleep(86400) # 24 hours


def delete_old_files():
    while True:
        print(f"Running periodic removal of old files")
        try:
            for item_name in os.listdir(data_path):
                vid_path = os.path.join(data_path, item_name)
                if not os.path.isdir(vid_path): continue

                keepalive_file = os.path.join(vid_path, 'keepalive')
                mtime = 0
                if os.path.exists(keepalive_file):
                    try:
                        with open(keepalive_file, 'r') as f:
                            mtime = int(f.read())
                    except Exception:
                        pass
                if time.time() - mtime > max_video_age:
                    print(f"Deleting old directory: {vid_path}")
                    shutil.rmtree(vid_path)

        except Exception as e:
            print(f"Error in delete_old_files: {e}")

        time.sleep(max_video_age / 2)



if __name__ == '__main__':

    if getattr(sys, 'frozen', False): External.load_updates()

    for item_name in os.listdir(data_path):
        item = os.path.join(data_path, item_name)
        if not os.path.isdir(item): os.remove(item)

    Thread(target=delete_old_files, daemon=True).start()
    Thread(target=ytdlp_download, daemon=True).start()

    def pid_watcher():
        print(f"Watching process {linked_pid}")
        while True:
            time.sleep(1)
            if not psutil.pid_exists(linked_pid):
                print(f"Process {linked_pid} exited. Exiting.")
                os._exit(0)

    if linked_pid != 0: Thread(target=pid_watcher, daemon=True).start()

    if publish_with_cloudflare:
        External.publish_with_cf(port=port, app_title=app_title)

    import uvicorn
    if getattr(sys, 'frozen', False):
        from app import wsgi
        uvicorn.run(wsgi, host='0.0.0.0', port=port, workers=1, lifespan='off')
    else:
        uvicorn.run("app:wsgi", host='0.0.0.0', port=port, workers=4, lifespan='off')
