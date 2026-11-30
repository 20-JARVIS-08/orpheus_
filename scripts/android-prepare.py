#!/usr/bin/env python3
"""Builds the Android project for ORPHEUS (everything except the final gradle step).

Needs: Node, and `npm install --no-save @capacitor/core@7 @capacitor/cli@7 @capacitor/android@7`.
Run from the repo root:  python scripts/android-prepare.py
Then:  cd android && ./gradlew assembleDebug   (APK: android/app/build/outputs/apk/debug/)
"""
import glob, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
WIN = os.name == 'nt'


def run(*a):
    subprocess.run(list(a), check=True, shell=WIN)


# 0) AI vocal removal files (models + onnxruntime-web engine, ~120 MB): downloaded once, then bundled into the APK
AI_NEEDED = ['models/vocal.onnx', 'models/vocal-fast.onnx', 'vendor/ort/ort.min.js',
             'vendor/ort/ort-wasm-simd-threaded.jsep.mjs', 'vendor/ort/ort-wasm-simd-threaded.jsep.wasm']
if not all(os.path.exists(f) for f in AI_NEEDED):
    run('node', 'setup-ai.js')

# 1) web files -> www/ (no service worker or Windows-only files in the app)
shutil.rmtree('www', ignore_errors=True)
os.makedirs('www')
for f in ('index.html', 'manifest.webmanifest', 'vocal-worklet.js', 'sep-worker.js', 'live.js'):
    shutil.copy(f, 'www')
for d in ('fonts', 'icons', 'lib', 'vendor', 'models', 'samples'):   # samples/ = violin recordings (optional folder)
    if d != 'samples' or os.path.isdir(d):
        shutil.copytree(d, os.path.join('www', d))

# 1b) Capacitor's JavaScript runtime (defines Capacitor.registerPlugin / convertFileSrc). The native side only injects a tiny
#     bridge. If this runtime cannot be added the app still works (index.html talks to the bridge directly), so never fail here.
def add_runtime():
    dst = os.path.join('www', 'capacitor-core.js')
    dist = os.path.join('node_modules', '@capacitor', 'core', 'dist')
    ready = os.path.join(dist, 'capacitor.js')
    try:
        if os.path.exists(ready):
            shutil.copy(ready, dst)
        else:
            print('note: %s not found (dist has: %s); bundling the runtime with esbuild' % (ready, os.listdir(dist) if os.path.isdir(dist) else 'no dist folder'))
            entry = '.capacitor-entry.js'
            open(entry, 'w').write("import { Capacitor } from '@capacitor/core';\nwindow.Capacitor = Capacitor;\n")
            try:
                run('npx', '--yes', 'esbuild', entry, '--bundle', '--format=iife', '--minify', '--outfile=' + dst)
            finally:
                if os.path.exists(entry):
                    os.remove(entry)
        wi = os.path.join('www', 'index.html')
        h = open(wi, encoding='utf-8').read()
        if os.path.exists(dst) and '<head>' in h and 'capacitor-core.js' not in h:
            open(wi, 'w', encoding='utf-8').write(h.replace('<head>', '<head><script src="capacitor-core.js"></script>', 1))
            print('Capacitor runtime added')
        else:
            print('WARNING: Capacitor runtime not added; the app will use the direct bridge fallback')
    except Exception as e:
        print('WARNING: Capacitor runtime step failed (%s); the app will use the direct bridge fallback' % e)


add_runtime()

# 2) android project
if not os.path.isdir('android'):
    run('npx', 'cap', 'add', 'android')
run('npx', 'cap', 'sync', 'android')

# 3) native plugin + MainActivity
java_dir = os.path.join('android', 'app', 'src', 'main', 'java', 'com', 'orpheus', 'audio')
os.makedirs(java_dir, exist_ok=True)
for f in glob.glob('android/app/src/main/java/**/MainActivity.java', recursive=True):
    if os.path.abspath(os.path.dirname(f)) != os.path.abspath(java_dir):
        os.remove(f)
for f in ('MediaLibraryPlugin.java', 'MainActivity.java'):
    shutil.copy(os.path.join('android-overlay', f), java_dir)

# 4) permissions
mf = os.path.join('android', 'app', 'src', 'main', 'AndroidManifest.xml')
x = open(mf, encoding='utf-8').read()
perms = [
    '<uses-permission android:name="android.permission.READ_MEDIA_AUDIO" />',
    '<uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE" android:maxSdkVersion="32" />',
    '<uses-permission android:name="android.permission.WAKE_LOCK" />',
]
add = ''.join('    ' + p + '\n' for p in perms if p.split('"')[1] not in x)
if add:
    x = x.replace('</manifest>', add + '</manifest>')
    open(mf, 'w', encoding='utf-8').write(x)

# 4b) more memory for Gradle: the AI models make the APK big
gp = os.path.join('android', 'gradle.properties')
if os.path.exists(gp):
    g = open(gp, encoding='utf-8').read()
    g2 = re.sub(r'org\.gradle\.jvmargs=.*', 'org.gradle.jvmargs=-Xmx3g -Dfile.encoding=UTF-8', g)
    if g2 == g and 'org.gradle.jvmargs' not in g:
        g2 = g.rstrip('\n') + '\norg.gradle.jvmargs=-Xmx3g -Dfile.encoding=UTF-8\n'
    open(gp, 'w', encoding='utf-8').write(g2)

# 4c) stable signing key + increasing version code.
#     A fresh CI machine would otherwise invent a new random debug key on every build, and Android refuses to
#     install an update signed with a different key than the installed one ("App not installed").
import time
shutil.copy(os.path.join('android-overlay', 'orpheus.jks'), os.path.join('android', 'app', 'orpheus.jks'))
bg = os.path.join('android', 'app', 'build.gradle')
g = open(bg, encoding='utf-8').read()
if 'signingConfigs.orpheus' not in g:
    sign = ("    signingConfigs {\n        orpheus {\n            storeFile file('orpheus.jks')\n"
            "            storePassword 'orpheus-app'\n            keyAlias 'orpheus'\n            keyPassword 'orpheus-app'\n        }\n    }\n")
    g, n1 = re.subn(r'(\n\s*android\s*\{[^\n]*\n)', lambda m: m.group(1) + sign, g, count=1)
    g, n2 = re.subn(r'(buildTypes\s*\{)', lambda m: m.group(1) + "\n        debug {\n            signingConfig signingConfigs.orpheus\n        }", g, count=1)
    g, n3 = re.subn(r'(\n\s*release\s*\{)', lambda m: m.group(1) + "\n            signingConfig signingConfigs.orpheus", g, count=1)
    if not (n1 and n2 and n3):
        sys.exit('Could not patch android/app/build.gradle for signing (%s/%s/%s). Capacitor template changed?' % (n1, n2, n3))
vc = os.environ.get('ORPHEUS_VERSION_CODE') or str(int(time.time() // 60))   # minutes since 1970: always larger than the previous build
g, n4 = re.subn(r'versionCode\s*=?\s*\d+', 'versionCode ' + vc, g, count=1)
if not n4:
    sys.exit('versionCode not found in build.gradle')
open(bg, 'w', encoding='utf-8').write(g)
print('signing + versionCode', vc, 'ok')

# 5) launcher icons (adaptive: maskable icon on its own background colour)
try:
    from PIL import Image
    res = os.path.join('android', 'app', 'src', 'main', 'res')
    mask = Image.open('icons/icon-maskable-512.png').convert('RGBA')
    full = Image.open('icons/icon-512.png').convert('RGBA')
    bg = mask.getpixel((2, 2))
    sizes = {'mdpi': (48, 108), 'hdpi': (72, 162), 'xhdpi': (96, 216), 'xxhdpi': (144, 324), 'xxxhdpi': (192, 432)}
    for d, (leg, fg) in sizes.items():
        p = os.path.join(res, 'mipmap-' + d)
        os.makedirs(p, exist_ok=True)
        full.resize((leg, leg), Image.LANCZOS).save(os.path.join(p, 'ic_launcher.png'))
        full.resize((leg, leg), Image.LANCZOS).save(os.path.join(p, 'ic_launcher_round.png'))
        mask.resize((fg, fg), Image.LANCZOS).save(os.path.join(p, 'ic_launcher_foreground.png'))
    os.makedirs(os.path.join(res, 'values'), exist_ok=True)
    open(os.path.join(res, 'values', 'ic_launcher_background.xml'), 'w').write(
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">#%02X%02X%02X</color>\n</resources>\n' % bg[:3])
except Exception as e:
    print('icon step skipped:', e, file=sys.stderr)

print('\nAndroid project ready. Build the APK with:\n  cd android && ./gradlew assembleDebug')
