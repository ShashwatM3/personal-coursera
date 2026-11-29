/* Shared across course players; no credentials are sent to the browser. */
window.CourseChat = {
  attach(item, media) {
    window.CourseChat.cleanup?.();
    const base = location.pathname.replace(/\/$/, '').replace(/\/index\.html$/, '');
    const storageKey = `course-chat:${base}:${item.id}`;
    let saved = {};
    try { saved = JSON.parse(localStorage.getItem(storageKey) || '{}'); } catch (_) {}
    saved = saved && typeof saved === 'object' ? saved : {};
    let messages = Array.isArray(saved.messages) ? saved.messages.filter(m => m && ['user','assistant'].includes(m.role) && typeof m.content === 'string') : [], seconds = media.currentTime || 0;
    let ready = false, busy = false, timer, disposed = false;
    const wrapper = media.closest('.player, .aplayer');
    wrapper.classList.add('chat-player');
    const cleanupCaptions = window.CourseCaptions?.attach(item, media, base);
    if (item.type === 'video') media.setAttribute('controlslist', 'nofullscreen');
    const launch = document.createElement('button');
    launch.type = 'button'; launch.className = 'chat-launch'; launch.textContent = 'Chat about this';
    launch.setAttribute('aria-expanded', 'false'); launch.setAttribute('aria-controls', 'courseChatPanel');
    wrapper.append(launch);
    const panel = document.createElement('section');
    panel.id = 'courseChatPanel'; panel.className = 'chat-panel'; panel.hidden = true;
    panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-label', 'Chat about this lesson');
    panel.innerHTML = `<div class="chat-head"><div class="chat-heading"><strong>Chat about this</strong><small></small></div><button type="button" class="chat-clear">New chat</button><button type="button" class="chat-close" aria-label="Close chat">✕</button></div><div class="chat-status" role="status"></div><div class="chat-log" role="log" aria-live="polite"></div><form class="chat-form"><label for="chatQuestion">Your question and playback timestamp</label><textarea id="chatQuestion" maxlength="19000" placeholder="What would you like explained?"></textarea><button type="button" class="chat-stamp">Use current time</button><button class="chat-send" type="submit" disabled>Send</button></form>`;
    const backdrop = document.createElement('div');
    backdrop.className = 'chat-backdrop'; backdrop.hidden = true; backdrop.setAttribute('aria-hidden', 'true');
    wrapper.append(backdrop);
    wrapper.append(panel);
    panel.querySelector('small').textContent = item.title;
    const input = panel.querySelector('textarea'), log = panel.querySelector('.chat-log'), status = panel.querySelector('.chat-status'), send = panel.querySelector('.chat-send');
    input.value = typeof saved.draft === 'string' ? saved.draft : '';
    const mobile = window.matchMedia('(max-width:860px)');
    const viewport = window.visualViewport;
    const updateViewport = () => {
      const modal = mobile.matches && !panel.hidden;
      document.body.classList.toggle('course-chat-open', modal);
      backdrop.hidden = !modal;
      panel.setAttribute('aria-modal', String(modal));
      panel.style.setProperty('--chat-viewport-height', `${viewport?.height ?? window.innerHeight}px`);
      panel.style.setProperty('--chat-viewport-bottom', `${Math.max(0, window.innerHeight - (viewport?.height ?? window.innerHeight) - (viewport?.offsetTop ?? 0))}px`);
    };
    mobile.addEventListener('change', updateViewport);
    viewport?.addEventListener('resize', updateViewport);
    viewport?.addEventListener('scroll', updateViewport);
    const persist = () => { try { localStorage.setItem(storageKey, JSON.stringify({messages:messages.slice(0, messages.length - messages.length % 2), draft:messages.length % 2 ? messages[messages.length-1].content : input.value})); } catch (_) {} };
    const fmt = t => { const n = Math.floor(t); return (n >= 3600 ? `${Math.floor(n/3600)}:` : '') + `${String(Math.floor(n/60)%60).padStart(2,'0')}:${String(n%60).padStart(2,'0')}`; };
    const stamp = () => {
      seconds = media.currentTime || 0;
      input.value = input.value.replace(/\s*\[At \d+:\d{2}(?::\d{2})?\]\s*$/, '').trimEnd() + `\n[At ${fmt(seconds)}]`;
      persist(); input.focus(); input.setSelectionRange(0, 0);
    };
    function render() {
      log.replaceChildren();
      if (!messages.length) { const p = document.createElement('p'); p.textContent = 'Ask about this moment or anything in the full recording. Answers use the spoken transcript; the AI cannot see the video image.'; log.append(p); }
      for (const message of messages) {
        const div = document.createElement('div'); div.className = `chat-message ${message.role}`;
        const label = document.createElement('strong'); label.textContent = message.role === 'user' ? 'You' : 'Tutor'; div.append(label);
        for (const part of message.content.split(/(\[(?:\d+:)?\d{1,2}:\d{2}(?:[–—-](?:\d+:)?\d{1,2}:\d{2})?\])/g)) {
          if (/^\[(?:\d+:)?\d{1,2}:\d{2}(?:[–—-](?:\d+:)?\d{1,2}:\d{2})?\]$/.test(part)) {
            const b = document.createElement('button'); b.type = 'button'; b.className = 'chat-seek'; b.textContent = part;
            b.title = 'Jump to this time'; b.onclick = () => { media.currentTime = part.slice(1,-1).split(/[–—-]/)[0].split(':').reduce((n,x) => n*60+Number(x),0); }; div.append(b);
          } else div.append(document.createTextNode(part));
        }
        log.append(div);
      }
      log.scrollTop = log.scrollHeight;
    }
    async function api(path, body) {
      const response = await fetch(base + path, body ? {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)} : {});
      const data = await response.json();
      if (!response.ok) throw Error(data.error || 'The request failed. Please retry.');
      return data;
    }
    async function poll() {
      try {
        const data = await api(`/api/chat/transcript?item=${encodeURIComponent(item.src)}`);
        if (disposed) return;
        ready = data.status === 'ready'; send.disabled = busy || !ready;
        status.textContent = ready ? `Full transcript ready · ${data.source}. Questions use your configured AI provider.` : data.message || 'Preparing the full timed transcript…';
        if (data.status === 'preparing' || data.status === 'idle') timer = setTimeout(poll, 2000);
      } catch (e) { status.textContent = e.message; }
    }
    launch.onclick = async () => {
      panel.hidden = false; launch.hidden = true; launch.setAttribute('aria-expanded', 'true'); updateViewport(); media.pause(); stamp(); render();
      status.textContent = 'Loading the full timed transcript…';
      try { await api('/api/chat/transcript', {item:item.src}); clearTimeout(timer); poll(); } catch (e) { status.textContent = e.message; }
    };
    const close = () => { input.blur(); panel.hidden = true; updateViewport(); launch.hidden = false; launch.setAttribute('aria-expanded', 'false'); launch.focus({preventScroll:true}); persist(); };
    backdrop.onclick = close;
    panel.querySelector('.chat-close').onclick = close;
    panel.addEventListener('keydown', e => {
      if (e.key === 'Escape') { e.stopPropagation(); close(); }
      if (e.key === 'Tab' && mobile.matches) {
        const controls = [...panel.querySelectorAll('button:not(:disabled),textarea')];
        const first = controls[0], last = controls[controls.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
    panel.querySelector('.chat-stamp').onclick = stamp;
    panel.querySelector('.chat-clear').onclick = () => { if (busy) return; messages = []; input.value = ''; stamp(); render(); persist(); };
    input.oninput = persist;
    panel.querySelector('form').onsubmit = async e => {
      e.preventDefault(); if (busy || !ready || !input.value.replace(/\[At [\d:]+\]/g,'').trim()) return;
      const question = input.value.trim();
      const match = question.match(/\[At (\d+(?::\d{2}){1,2})\]/g);
      seconds = match ? match[match.length-1].slice(4,-1).split(':').reduce((n,x) => n*60+Number(x),0) : media.currentTime || 0;
      busy = true; send.disabled = true; status.textContent = 'Your tutor is reading the transcript…';
      const pending = {role:'user', content:question}; messages.push(pending); input.value = ''; render();
      try {
        const data = await api('/api/chat', {item:item.src, seconds, messages});
        messages.push({role:'assistant', content:data.reply});
        status.textContent = 'Full transcript in context · Timestamp citations jump to the recording.';
        stamp();
      } catch (e) { messages.pop(); input.value = question; status.textContent = e.message; }
      finally { busy = false; send.disabled = !ready; render(); persist(); }
    };
    input.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); panel.querySelector('form').requestSubmit(); } });
    let leaveTheater, surfaceClick;
    if (item.type === 'video') {
      // Some embedded browsers omit the native play/pause action on the video surface.
      surfaceClick = e => {
        const bounds = media.getBoundingClientRect();
        if (e.target !== media || e.detail === 0 || e.clientY >= bounds.bottom - 60) return;
        const wasPaused = media.paused;
        media.blur();
        setTimeout(() => {
          if (disposed || media.paused !== wasPaused) return;
          if (wasPaused) media.play().catch(() => {});
          else media.pause();
        }, 0);
      };
      media.addEventListener('click', surfaceClick);
      const expand = document.createElement('button'); expand.type = 'button'; expand.className = 'chat-expand'; expand.textContent = 'Fullscreen';
      expand.onclick = async () => {
        if (wrapper.classList.contains('chat-theater')) { wrapper.classList.remove('chat-theater'); expand.textContent = 'Fullscreen'; return; }
        try { if (document.fullscreenElement) await document.exitFullscreen(); else await wrapper.requestFullscreen(); }
        catch (_) { wrapper.classList.add('chat-theater'); expand.textContent = 'Exit fullscreen'; }
      };
      leaveTheater = e => { if (e.key === 'Escape') { wrapper.classList.remove('chat-theater'); expand.textContent = 'Fullscreen'; } };
      document.addEventListener('keydown', leaveTheater);
      wrapper.append(expand);
    }
    const observer = new MutationObserver(() => { if (!media.isConnected) window.CourseChat.cleanup?.(); });
    observer.observe(document.getElementById('app') || document.body, {childList:true, subtree:true});
    window.CourseChat.cleanup = () => { disposed = true; cleanupCaptions?.(); clearTimeout(timer); observer.disconnect(); mobile.removeEventListener('change', updateViewport); viewport?.removeEventListener('resize', updateViewport); viewport?.removeEventListener('scroll', updateViewport); document.body.classList.remove('course-chat-open'); backdrop.remove(); if (surfaceClick) media.removeEventListener('click', surfaceClick); if (leaveTheater) document.removeEventListener('keydown', leaveTheater); persist(); panel.remove(); launch.remove(); window.CourseChat.cleanup = null; };
  }
};
