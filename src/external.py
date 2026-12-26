import glob
import importlib.metadata
import os
import shutil
import subprocess
import sys
import threading


ffmpeg_version = '-'
js_runtime_version = 'Node-'
app_version = '-'

class External:


    _reload_lock = threading.Lock()
    _loaded_version = None
    _updates_dir = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~/.cache'), 'ytdlp-web-player')


    @staticmethod
    def yt_dlp():
        with External._reload_lock:
            version = None
            try:
                importlib.invalidate_caches()
                version = importlib.metadata.version('yt-dlp')
                if version != External._loaded_version:
                    for name in [m for m in list(sys.modules) if m.startswith('yt_dlp')]: sys.modules.pop(name, None)
            except Exception as e:
                print(f'Warning: yt-dlp reload check failed: {e}')
            import yt_dlp
            External._loaded_version = version
        return yt_dlp


    @staticmethod
    def _pip_install(*args):
        if getattr(sys, 'frozen', False) and '--target' not in args: raise RuntimeError('This environment does not allow installing packages')
        try:
            return subprocess.run([sys.executable or 'python3', '-m', 'pip', 'install', '--upgrade', *args], capture_output=True, text=True, timeout=120, check=True)
        except Exception as e:
            print(f'Warning: pip install of {args[-1]} failed: {e}')


    @staticmethod
    def load_updates():
        updates = sorted(glob.glob(os.path.join(External._updates_dir, 'yt-dlp-*')), key=os.path.getmtime)
        sys.path[:0] = updates[-1:]
        for old in updates[:-1]: shutil.rmtree(old, ignore_errors=True)


    @staticmethod
    def download_ytdlp():
        print('Downloading latest yt-dlp...')
        try:
            temp = os.path.join(External._updates_dir, 'temp')
            args = ['--only-binary', ':all:', '--no-compile', '--target', temp] if getattr(sys, 'frozen', False) else []
            if args: shutil.rmtree(temp, ignore_errors=True)
            External._pip_install(*args, 'yt-dlp[default,curl-cffi]') or External._pip_install(*args, 'yt-dlp')
            if args:
                update = os.path.join(External._updates_dir, 'yt-dlp-' + next(importlib.metadata.distributions(name='yt-dlp', path=[temp])).version)
                if os.path.exists(update) and External.get_ytdlp_version() == '-': shutil.rmtree(update)
                if not os.path.exists(update): os.rename(temp, update)
                if update not in sys.path: sys.path.insert(0, update)
                shutil.rmtree(temp, ignore_errors=True)
            print(f'yt-dlp downloaded')
        except Exception as e:
            print(f'Warning: yt-dlp update failed: {e}')


    @staticmethod
    def download_ffmpeg() -> str|None:
        try:
            p = os.path.dirname(__file__)
            for f in os.listdir(p):
                if f.startswith('ffmpeg') and not f.endswith('py'): return os.path.abspath(os.path.join(p, f))
            if f := shutil.which("ffmpeg"): return os.path.abspath(f)
            try:
                import pyffmpeg # type: ignore
            except Exception:
                print('Installing "pyffmpeg" to project\'s environment')
                External._pip_install('pyffmpeg')
                import pyffmpeg # type: ignore
            return os.path.abspath(pyffmpeg.FFmpeg().get_ffmpeg_bin())
        except Exception:
            return None


    @staticmethod
    def download_deno() -> str|None:
        try:
            p = os.path.dirname(__file__)
            for f in os.listdir(p):
                if f.startswith('deno') or f.startswith('node'): return os.path.abspath(os.path.join(p, f))
            if f := shutil.which("deno") or shutil.which("node"): return os.path.abspath(f)
            try:
                import deno # type: ignore
            except Exception:
                print('Installing "deno" to project\'s environment')
                External._pip_install('deno')
                import deno # type: ignore
            return os.path.abspath(deno.find_deno_bin())
        except Exception:
            return None


    @staticmethod
    def get_js_runtime_version(js_runtime_path):
        global js_runtime_version
        if js_runtime_version != 'Node-': return js_runtime_version
        try:
            ver_str = subprocess.run([js_runtime_path, '--version'], capture_output=True).stdout.splitlines()[0].decode()
            js_runtime_version = ver_str.split("(")[0].split("deno")[-1].strip() or 'Node-'
            js_runtime_version = ('Deno' if 'deno' in ver_str.lower() else 'Node') + js_runtime_version
        except Exception:
            js_runtime_version = 'Node-'
        return js_runtime_version


    @staticmethod
    def get_ffmpeg_version(ffmpeg_path):
        global ffmpeg_version
        if ffmpeg_version != '-': return ffmpeg_version
        try:
            ver_str = subprocess.run([ffmpeg_path, '-version'], capture_output=True).stdout.splitlines()[0].decode()
            ffmpeg_version = ver_str.split("sion")[-1].split("Copyright")[0] or '-'
        except Exception:
            ffmpeg_version = '-'
        return ffmpeg_version


    @staticmethod
    def get_app_version():
        global app_version
        if app_version != '-': return app_version
        try:
            if os.path.exists('version.txt'):
                with open('version.txt', 'r') as f:
                    app_version = f.read()
            else:
                import version
                shutil.move('version.txt', 'version-dynamic.txt')
                with open('version-dynamic.txt', 'r') as f:
                    app_version = f.read()
        except Exception as e:
            print(e)
            return '-'
        return app_version


    @staticmethod
    def get_ytdlp_version():
        try:
            return External.yt_dlp().version.__version__ or '-'
        except:
            return '-'


    @staticmethod
    def publish_with_cf(port: int, app_title: str):
        try:
            from pycloudflared import try_cloudflare # type: ignore
        except Exception:
            print('Installing "pycloudflared" to project\'s environment')
            External._pip_install('pycloudflared')
            from pycloudflared import try_cloudflare # type: ignore
        cf_url = try_cloudflare(port=port)[0]
        print('\n\n' + '#'*100 + '\n\n' + app_title +' is accessible on: ' + cf_url + '\n\n' + '#'*100 + '\n\n')
