/* A bounded luma-only unsharp pass for an already interpolated gallery crop. */
self.onmessage = ({ data: { pixels, width, height, radius } }) => {
    const size = width * height;
    if (size > 2_000_000 || radius < 1 || radius > 3 || pixels.byteLength !== size * 4) return;
    const image = new Uint8ClampedArray(pixels);
    const luma = new Uint8Array(size);
    for (let i = 0, j = 0; i < size; i++, j += 4) {
        luma[i] = (54 * image[j] + 183 * image[j + 1] + 19 * image[j + 2]) >> 8;
    }
    const stride = width * radius;
    for (let y = radius; y < height - radius; y++) {
        for (let x = radius, i = y * width + x; x < width - radius; x++, i++) {
            const j = i * 4;
            if (image[j + 3] !== 255 || image[j - radius * 4 + 3] !== 255 || image[j + radius * 4 + 3] !== 255 ||
                image[j - stride * 4 + 3] !== 255 || image[j + stride * 4 + 3] !== 255) continue;
            const edge = 4 * luma[i] - luma[i - radius] - luma[i + radius] - luma[i - stride] - luma[i + stride];
            // Suppress small changes (often JPEG noise), cap adjustment to
            // 10/255 to avoid halos, and preserve chroma by adjusting RGB equally.
            const adjust = Math.max(-10, Math.min(10, Math.trunc(edge * 0.16)));
            if (Math.abs(adjust) < 2) continue;
            image[j] += adjust;
            image[j + 1] += adjust;
            image[j + 2] += adjust;
        }
    }
    self.postMessage(pixels, [pixels]);
};
