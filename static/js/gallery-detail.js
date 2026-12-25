/* Native, viewport-sized detail rendering, loaded on the first zoom. */
export function createGalleryDetail({ lightbox, lbImg, lbImgContainer, canRefine }) {
    // Keep transforms responsive while moving; refine only the visible crop
    // at the display's physical pixel density once the interaction settles.
    const detail = document.createElement('canvas');
    detail.className = 'lightbox-detail';
    detail.setAttribute('aria-hidden', 'true');
    detail.hidden = true;
    let detailTimer, detailWorker, detailRevision = 0;
    const maxDetailPixels = 4_000_000;
    const maxSharpenPixels = 2_000_000;

    function discardDetail() {
        clearTimeout(detailTimer);
        detailRevision++;
        if (detailWorker) detailWorker.terminate();
        detailWorker = null;
        detail.hidden = true;
        detail.remove();
        // Release the backing store when the lightbox closes or zoom resets.
        if (detail.width !== 1 || detail.height !== 1) detail.width = detail.height = 1;
    }

    function scheduleDetail() {
        discardDetail();
        if (!canRefine()) return;
        detailTimer = setTimeout(refineDetail, 120);
    }

    function refineDetail() {
        if (!lightbox.isConnected || !canRefine()) return;
        // The entrance animation changes screen geometry. Sample its final frame.
        if (document.getElementById('lightboxWrapper').getAnimations?.().some(a => a.playState === 'running')) {
            detailTimer = setTimeout(refineDetail, 100);
            return;
        }
        const frame = lbImgContainer.getBoundingClientRect();
        const rect = lbImg.getBoundingClientRect();
        const dpr = window.devicePixelRatio || 1;
        const border = getComputedStyle(lbImgContainer);
        const cssWidth = frame.width - parseFloat(border.borderLeftWidth) - parseFloat(border.borderRightWidth);
        const cssHeight = frame.height - parseFloat(border.borderTopWidth) - parseFloat(border.borderBottomWidth);
        const width = Math.round(cssWidth * dpr);
        const height = Math.round(cssHeight * dpr);
        const pixels = width * height;
        // Never substitute a lower-resolution canvas or allocate an unbounded
        // zoom-sized texture. Large views keep the browser's normal image path.
        if (!width || !height || pixels > maxDetailPixels || !lbImg.naturalWidth) return;
        const revision = detailRevision;
        try {
            detail.width = width;
            detail.height = height;
            const sx = width / cssWidth, sy = height / cssHeight;
            const magnification = Math.max(rect.width * sx / lbImg.naturalWidth, rect.height * sy / lbImg.naturalHeight);
            const sharpen = pixels <= maxSharpenPixels && magnification > 1.1 && typeof Worker === 'function';
            const ctx = detail.getContext('2d', { willReadFrequently: true });
            if (!ctx) return;
            ctx.imageSmoothingEnabled = true;
            ctx.imageSmoothingQuality = 'high';
            ctx.drawImage(lbImg, (rect.left - frame.left - lbImgContainer.clientLeft) * sx,
                (rect.top - frame.top - lbImgContainer.clientTop) * sy, rect.width * sx, rect.height * sy);
            // Show the high-quality crop immediately. Sharpen only interpolated
            // pixels, not a native-resolution image, and run it off the UI thread.
            lbImgContainer.append(detail);
            detail.hidden = false;
            detail.dataset.mode = 'resampled';
            if (!sharpen) return;
            const data = ctx.getImageData(0, 0, width, height);
            const worker = new Worker(new URL('./gallery-sharpen.js', import.meta.url));
            detailWorker = worker;
            const finish = () => {
                worker.terminate();
                if (detailWorker === worker) detailWorker = null;
            };
            worker.onerror = finish;
            worker.onmessage = event => {
                if (revision === detailRevision && detail.isConnected && lightbox.isConnected) {
                    ctx.putImageData(new ImageData(new Uint8ClampedArray(event.data), width, height), 0, 0);
                    detail.dataset.mode = 'sharpened';
                }
                finish();
            };
            const radius = Math.min(3, Math.max(1, Math.round(magnification / 2)));
            worker.postMessage({ pixels: data.data.buffer, width, height, radius }, [data.data.buffer]);
        } catch {
            // A denied canvas/worker or unsupported browser still has the full
            // original image and the regular native interpolation path.
            if (detailWorker) detailWorker.terminate();
            detailWorker = null;
        }
    }

    const resizeDetail = typeof ResizeObserver === 'function' ? new ResizeObserver(() => {
        if (!lightbox.isConnected) { resizeDetail.disconnect(); discardDetail(); return; }
        scheduleDetail();
    }) : null;
    resizeDetail?.observe(lbImgContainer);
    return { discard: discardDetail, schedule: scheduleDetail };
}
