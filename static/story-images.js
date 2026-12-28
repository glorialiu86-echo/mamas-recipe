// A failed picture source does not fall back automatically. Give a dropped
// connection time to recover before requesting the smaller JPEG once.
for (const image of document.querySelectorAll(".origin-story picture img[data-fallback]")) {
  const retry = () => {
    const load = () => {
      if (image.naturalWidth || !image.isConnected) return;
      image.src = image.dataset.fallback;
      image.parentElement.querySelectorAll("source").forEach(source => source.remove());
    };
    if (navigator.onLine) setTimeout(load, 600);
    else window.addEventListener("online", load, {once: true});
  };
  if (image.complete && !image.naturalWidth) retry();
  else image.addEventListener("error", retry, {once: true});
}
