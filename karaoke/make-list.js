/* Builds karaoke/songs.json from the song folders.   Run it inside the karaoke/ folder:   node make-list.js
   One folder per song, e.g.
     karaoke/Googoosh - Pooyaa/
        instrumental.mp3   (voice removed: "instrumental", "inst", "karaoke", "no-vocals", "backing"...)
        vocal.mp3          (original with the singer: "vocal", "original", "song", "full"...)
        lyrics.lrc         (any .lrc file)
        cover.jpg          (any image; "cover" is preferred)
        info.json          (optional: {"title":"Pooyaa","artist":"Googoosh"}; otherwise the folder name "Artist - Title" is used)
*/
const fs = require('fs'), path = require('path');
const AUD = /\.(mp3|m4a|flac|wav|ogg|opus|aac|webm)$/i, IMG = /\.(jpe?g|png|webp|gif)$/i;
const INST = /^(instrumental|inst|karaoke|no[-_ .]?vocals?|minus[-_ .]?one|backing|بی.?صدا|کارائوکه)/i;
const VOC = /^(vocals?|original|song|with[-_ .]?vocals?|voice|full|اصلی)/i;
const out = [];
for (const d of fs.readdirSync(__dirname, { withFileTypes: true }).filter(x => x.isDirectory()).sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }))) {
   const files = fs.readdirSync(path.join(__dirname, d.name)), rel = f => d.name + '/' + f;
   const aud = files.filter(f => AUD.test(f)); if (!aud.length) continue;
   let iu = aud.find(f => INST.test(f)), vu = aud.find(f => VOC.test(f) && f !== iu);
   if (!iu && !vu) { if (aud.length == 1) vu = aud[0]; else { console.log('? ' + d.name + ': cannot tell which file is which — name them instrumental.* and vocal.*'); continue } }
   const lrc = files.find(f => /\.lrc$/i.test(f)), img = files.find(f => IMG.test(f) && /^(cover|art|folder|front)/i.test(f)) || files.find(f => IMG.test(f));
   let info = {}; try { info = JSON.parse(fs.readFileSync(path.join(__dirname, d.name, 'info.json'), 'utf8')) } catch { }
   const m = d.name.match(/^(.+?)\s+-\s+(.+)$/), s = { title: info.title || (m ? m[2] : d.name), artist: info.artist || (m ? m[1] : 'Unknown') };
   if (iu) s.instrumental = rel(iu); if (vu) s.vocal = rel(vu); if (lrc) s.lrc = rel(lrc); if (img) s.cover = rel(img);
   out.push(s); console.log('✓ ' + s.artist + ' - ' + s.title + '   [' + (iu ? 'instrumental' : '—') + ' + ' + (vu ? 'vocal' : '—') + (lrc ? ' + lyrics' : ' (no lyrics!)') + ']')
}
fs.writeFileSync(path.join(__dirname, 'songs.json'), JSON.stringify(out, null, 1) + '\n'); console.log('\nsongs.json written: ' + out.length + ' song(s)');
