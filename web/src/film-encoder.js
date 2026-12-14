// Turns decoded pictures into small JPEG blobs, off the main thread.
let cv, g;
onmessage = async ({ data: { i, bmp, w, h } }) => {
  try {
    if (!cv) { cv = new OffscreenCanvas(w, h); g = cv.getContext('2d', { alpha: false }); }
    g.drawImage(bmp, 0, 0, w, h); bmp.close(); postMessage({ i, blob: await cv.convertToBlob({ type: 'image/jpeg', quality: .92 }) });
  } catch (e) { postMessage({ err: String(e) }); }
};
