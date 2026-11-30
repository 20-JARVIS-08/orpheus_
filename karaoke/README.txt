KARAOKE — how to add songs
==========================

Every karaoke song lives in its own folder inside this karaoke/ folder:

    karaoke/
       Googoosh - Pooyaa/
          instrumental.mp3    the song WITHOUT the singer's voice (backing track)
          vocal.mp3           the original song WITH the singer
          lyrics.lrc          synced lyrics (timestamps like [00:12.50]line)
          cover.jpg           cover picture (optional)
       songs.json             the list the site reads (made by make-list.js)
       make-list.js

Steps
 1. Make a folder for the song: "Artist - Title".
 2. Put the files in it (names that start with: instrumental / inst / karaoke / no-vocals
    for the voice-free file, and vocal / original / song for the one with the singer).
 3. In the karaoke folder run:   node make-list.js      (it rewrites songs.json)
 4. Upload the whole karaoke/ folder next to index.html.  Done.

What the visitor sees
 - A "Karaoke" tab in the library with all your songs.
 - Two modes (switch any time, the song keeps playing from the same place):
      * Karaoke · voice removed  -> plays instrumental.mp3
      * Original · with singer   -> plays vocal.mp3
   On a phone the mic button in Now Playing switches the mode too; on a computer the key V does.
 - The lyrics are shown big and each line fills in while it is sung.

If a song has only ONE audio file
 - only the original (vocal): "voice removed" mode uses the live vocal remover on it;
 - only the instrumental: the "With singer" button is disabled for that song.

Lyrics (.lrc)
 - Save the file as UTF-8 (Windows-1256 also works). Persian lines are filled right-to-left.
 - An empty line like  [01:30.00]  shows a ♪ (instrumental break).

Writing songs.json by hand (instead of make-list.js)
 [
   { "title": "Pooyaa", "artist": "Googoosh",
     "instrumental": "Googoosh - Pooyaa/instrumental.mp3",
     "vocal":        "Googoosh - Pooyaa/vocal.mp3",
     "lrc":          "Googoosh - Pooyaa/lyrics.lrc",
     "cover":        "Googoosh - Pooyaa/cover.jpg" }
 ]
 Paths are relative to the karaoke/ folder. Files that do not exist are ignored.

------------------------------------------------------------------------
کارائوکه — طرز اضافه کردن آهنگ

۱. برای هر آهنگ یک پوشه بسازید: «خواننده - نام آهنگ»
۲. داخلش بگذارید: instrumental.mp3 (بدون صدای خواننده)، vocal.mp3 (با صدای خواننده)،
   lyrics.lrc (متن همگام) و cover.jpg (کاور، اختیاری)
۳. داخل پوشه‌ی karaoke دستور  node make-list.js  را اجرا کنید (فایل songs.json ساخته می‌شود)
۴. کل پوشه‌ی karaoke را کنار index.html آپلود کنید.

بازدیدکننده تب «Karaoke» را می‌بیند و می‌تواند هر لحظه بین دو حالت «صدای خواننده حذف‌شده» و
«با صدای خواننده» جابه‌جا شود؛ آهنگ از همان نقطه ادامه پیدا می‌کند.
