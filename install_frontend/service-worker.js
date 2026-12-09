// Keep requests online so the hosting platform enforces its normal sign-in.
self.addEventListener('fetch', event => {
  if (event.request.mode === 'navigate') {
    event.respondWith(fetch(event.request));
  }
});
