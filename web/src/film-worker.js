// Streams the film, decodes it once and hands every frame back as a blob, in order.
import MP4Box from 'mp4box';
onmessage = async ({ data: { url, encoder } }) => {
  let failed = false; const fail = (e) => { if (failed) return; failed = true; postMessage({ err: String(e?.message ?? e) }); close(); };
  try {
    if (!self.VideoDecoder || !self.OffscreenCanvas) throw new Error('WebCodecs is not available');
    const queue = []; let fed = 0, finished = 0, index = 0, total = Infinity, size = [0, 0], wake = null;
    const nudge = () => { const f = wake; wake = null; f?.(); }, pause = () => new Promise((r) => { wake = r; setTimeout(nudge, 25); });
    const team = Array.from({ length: 4 }, () => { const k = new Worker(encoder); k.onmessage = ({ data }) => { if (data.err) return fail(data.err); finished++; postMessage(data); nudge(); }; k.onerror = (e) => fail(e.message); return k; });
    const decoder = new VideoDecoder({ error: fail, output: async (frame) => { const i = index++; try { const bmp = await createImageBitmap(frame); frame.close(); team[i % 4].postMessage({ i, bmp, w: size[0], h: size[1] }, [bmp]); } catch (e) { fail(e); } } });
    const file = MP4Box.createFile(); file.onError = fail;
    file.onReady = (info) => {
      const t = info.videoTracks[0]; total = t.nb_samples; size = [t.video.width, t.video.height];
      const box = file.getTrackById(t.id).mdia.minf.stbl.stsd.entries[0].avcC, ds = new MP4Box.DataStream(undefined, 0, MP4Box.DataStream.BIG_ENDIAN); box.write(ds);
      decoder.configure({ codec: t.codec, codedWidth: size[0], codedHeight: size[1], description: new Uint8Array(ds.buffer, 8) }); file.setExtractionOptions(t.id, null, { nbSamples: 20 }); file.start();
    };
    file.onSamples = (id, user, samples) => { queue.push(...samples); nudge(); };
    const feeding = (async () => {
      while (fed < total && !failed) {
        if (!queue.length || fed - finished > 16 || decoder.decodeQueueSize > 6) { await pause(); continue; }
        const s = queue.shift(); fed++; decoder.decode(new EncodedVideoChunk({ type: s.is_sync ? 'key' : 'delta', timestamp: 1e6 * s.cts / s.timescale, duration: 1e6 * s.duration / s.timescale, data: s.data }));
      }
      if (!failed) await decoder.flush();
    })();
    const res = await fetch(url); if (!res.ok) throw new Error(`film ${res.status}`);
    const reader = res.body.getReader(); let at = 0;
    for (;;) { const { done, value } = await reader.read(); if (done) break; const b = value.buffer.slice(value.byteOffset, value.byteOffset + value.byteLength); b.fileStart = at; at += b.byteLength; file.appendBuffer(b); }
    file.flush(); if (total === Infinity) throw new Error('no video track'); await feeding; while (finished < index && !failed) await pause();
    if (!failed) { postMessage({ done: true }); team.forEach((k) => k.terminate()); close(); }
  } catch (e) { fail(e); }
};
