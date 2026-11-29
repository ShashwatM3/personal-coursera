window.CourseCaptions = {
  attach(item, media, base) {
    const wrapper = media.closest('.player, .aplayer');
    const button = document.createElement('button');
    button.type = 'button'; button.className = 'caption-toggle'; button.textContent = 'CC';
    button.setAttribute('aria-label', 'Turn captions on'); button.setAttribute('aria-pressed', 'false');
    button.title = 'Automatic English captions'; wrapper.append(button);
    const audioText = document.createElement('div');
    audioText.className = 'audio-captions'; audioText.hidden = true;
    if (item.type === 'audio') wrapper.append(audioText);
    let track = media.querySelector('track'), enabled = false, disposed = false, timer, loaded = false;
    let preference = false;
    try { preference = localStorage.getItem('course-captions') === 'on'; } catch (_) {}
    function displayAudio() {
      if (item.type !== 'audio') return;
      audioText.textContent = enabled && track ? Array.from(track.track.activeCues || [], cue => cue.text).join('\n') : '';
      audioText.hidden = !audioText.textContent;
    }
    function apply() {
      if (disposed) return;
      track.track.mode = enabled ? (item.type === 'audio' ? 'hidden' : 'showing') : 'disabled';
      button.textContent = 'CC'; button.disabled = false;
      button.setAttribute('aria-pressed', String(enabled));
      button.setAttribute('aria-label', enabled ? 'Turn captions off' : 'Turn captions on');
      button.title = 'Automatic English captions';
      displayAudio();
    }
    function connect() {
      if (disposed) return;
      if (!track) {
        track = document.createElement('track'); track.kind = 'captions'; track.srclang = 'en';
        track.label = 'English (automatic)';
        track.src = `${base}/api/captions.vtt?item=${encodeURIComponent(item.src)}`;
        media.append(track);
      }
      track.addEventListener('load', () => { loaded = true; apply(); });
      track.addEventListener('error', fail);
      track.track.addEventListener('cuechange', displayAudio);
      loaded = track.readyState === 2;
      // A disabled text track does not load until its mode changes.
      track.track.mode = 'hidden';
      if (loaded) apply();
    }
    function fail() {
      if (disposed) return;
      enabled = false; loaded = false;
      if (track) { track.track.mode = 'disabled'; track.remove(); track = null; }
      button.textContent = 'CC · Retry'; button.disabled = false;
      button.setAttribute('aria-pressed', 'false'); button.setAttribute('aria-label', 'Retry loading captions');
      button.title = 'Captions could not load. Click to retry.';
      displayAudio();
    }
    async function poll() {
      try {
        const response = await fetch(`${base}/api/chat/transcript?item=${encodeURIComponent(item.src)}`);
        if (!response.ok) throw Error('Could not check captions');
        const data = await response.json(); if (disposed) return;
        if (data.status === 'ready') return connect();
        if (data.status === 'error') return fail();
        timer = setTimeout(poll, 2000);
      } catch (_) { fail(); }
    }
    async function turnOn() {
      enabled = true; button.disabled = true; button.textContent = 'Preparing captions…';
      button.title = 'The first preparation can take a few minutes.';
      if (track) return connect();
      try {
        const response = await fetch(`${base}/api/chat/transcript`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({item:item.src})});
        if (!response.ok) throw Error('Could not prepare captions');
        if (!disposed) poll();
      } catch (_) { fail(); }
    }
    button.onclick = () => {
      if (enabled) { enabled = false; apply(); }
      else if (loaded) { enabled = true; apply(); }
      else turnOn();
      try { localStorage.setItem('course-captions', enabled ? 'on' : 'off'); } catch (_) {}
    };
    media.textTracks.addEventListener('change', () => {
      if (disposed || !track || !loaded) return;
      enabled = track.track.mode !== 'disabled';
      button.setAttribute('aria-pressed', String(enabled));
      button.setAttribute('aria-label', enabled ? 'Turn captions off' : 'Turn captions on');
      displayAudio();
    });
    if (preference) turnOn();
    return () => { disposed = true; clearTimeout(timer); button.remove(); audioText.remove(); };
  }
};
