const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const html = fs.readFileSync(`${__dirname}/../web/course.html`, 'utf8');
let fullscreen = false, fullscreenClicks = 0;
const button = { click() { fullscreen = !fullscreen; fullscreenClicks++; } };
let captions = false, captionClicks = 0;
const captionButton = { click() { captions = !captions; captionClicks++; } };
let playCalls = 0, pauseCalls = 0;
let media = { currentTime: 30, duration: 100, paused: false,
  closest: () => ({ querySelector: selector => selector === '.chat-expand' ? button : selector === '.caption-toggle' ? captionButton : null }),
  play() { playCalls++; this.paused = false; return Promise.resolve(); },
  pause() { pauseCalls++; this.paused = true; } };
const context = { document: { querySelector: () => media } };
vm.createContext(context);
vm.runInContext(html.match(/function handleVideoKey\(e\) \{[\s\S]*?\n\}/)[0], context);
function press(key, options = {}) {
  const event = { key, target: { isContentEditable: false, closest: () => false },
    preventDefault() { this.prevented = true; }, stopPropagation() { this.stopped = true; }, ...options };
  context.handleVideoKey(event);
  return event;
}
assert.equal(press('ArrowRight').prevented, true);
assert.equal(media.currentTime, 32);
assert.equal(press('ArrowLeft').stopped, true);
assert.equal(media.currentTime, 30);
press('ArrowRight', { target: {} }); assert.equal(media.currentTime, 32);
media.currentTime = 1; press('ArrowLeft'); assert.equal(media.currentTime, 0);
media.currentTime = 99; press('ArrowRight'); assert.equal(media.currentTime, 100);
for (const options of [
  { target: { isContentEditable: true, closest: () => false } },
  { target: { isContentEditable: false, closest: () => ({}) } },
  { ctrlKey: true }, { metaKey: true }, { altKey: true }, { shiftKey: true }, { defaultPrevented: true }
]) {
  media.currentTime = 30;
  assert.equal(press('ArrowRight', options).prevented, undefined);
  assert.equal(media.currentTime, 30);
}
assert.equal(press('ArrowUp').prevented, undefined);
assert.equal(press(' ').prevented, true); assert.equal(media.paused, true);
press(' '); assert.equal(media.paused, false);
press(' ', { repeat: true }); assert.equal(playCalls, 1); assert.equal(pauseCalls, 1);
for (const options of [
  { target: { isContentEditable: true } }, { target: { closest: () => ({}) } },
  { ctrlKey: true }, { metaKey: true }, { altKey: true }, { shiftKey: true }
]) {
  assert.equal(press(' ', options).prevented, undefined);
  assert.equal(media.paused, false);
}
assert.equal(press('f').prevented, true); assert.equal(fullscreen, true);
press('F', { shiftKey: true }); assert.equal(fullscreen, false);
press('f', { repeat: true }); assert.equal(fullscreenClicks, 2);
for (const options of [
  { target: { isContentEditable: true } },
  { target: { closest: () => ({}) } },
  { ctrlKey: true }, { metaKey: true }, { altKey: true }
]) {
  assert.equal(press('f', options).prevented, undefined);
  assert.equal(fullscreenClicks, 2);
}
assert.equal(press('c').prevented, true); assert.equal(captions, true);
press('C', { shiftKey: true }); assert.equal(captions, false);
press('c', { repeat: true }); assert.equal(captionClicks, 2);
for (const options of [
  { target: { isContentEditable: true } }, { target: { closest: () => ({}) } },
  { ctrlKey: true }, { metaKey: true }, { altKey: true }, { defaultPrevented: true }
]) {
  assert.equal(press('c', options).prevented, undefined);
  assert.equal(captionClicks, 2);
}
media.duration = NaN; assert.equal(press('ArrowRight').prevented, undefined);
press('c'); assert.equal(captionClicks, 3);
press('f'); assert.equal(fullscreenClicks, 3);
media.closest = () => null; assert.equal(press('f').prevented, undefined);
assert.equal(press('c').prevented, undefined);
media = null; assert.equal(press('ArrowRight').prevented, undefined);
assert.equal(press('f').prevented, undefined);
assert.equal(press(' ').prevented, undefined);
assert.equal(press('c').prevented, undefined);
assert.equal(html.split("document.addEventListener('keydown', handleVideoKey, true)").length, 2);
console.log('Video key checks passed: Space, two-second arrows, fullscreen, captions, repeat, typing and modifiers.');
