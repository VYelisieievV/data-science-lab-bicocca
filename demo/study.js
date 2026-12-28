'use strict';
const one = (selector, root = document) => root.querySelector(selector);
const all = (selector, root = document) => [...root.querySelectorAll(selector)];
const menu = one('#menu');
const nav = one('nav');
function setMenu(open) {
  nav.classList.toggle('open', open);
  menu.setAttribute('aria-expanded', String(open));
}
menu.onclick = event => {
  const opening = !nav.classList.contains('open');
  setMenu(opening);
  if (opening && event.detail === 0) one('a', nav).focus();
};
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && nav.classList.contains('open')) {
    setMenu(false);
    menu.focus();
  }
});
document.addEventListener('click', e => {
  if (!menu.contains(e.target)) setMenu(false);
});
document.addEventListener('focusin', e => {
  if (!e.target.closest('header')) setMenu(false);
});
const links = all('nav a');
function track() {
  const last = window.scrollY + innerHeight >= document.documentElement.scrollHeight - 2;
  const section = last ? links.at(-1) : links.filter(a => one(a.hash).getBoundingClientRect().top <= 130).pop() || links[0];
  for (const a of links) {
    if (section === a) a.setAttribute('aria-current', 'location');
    else a.removeAttribute('aria-current');
  }
}
window.addEventListener('scroll', track, {passive: true});
window.addEventListener('resize', track);
function show(id) {
  const panel = document.getElementById(id);
  for (const block of panel.parentElement.children) block.hidden = block !== panel;
}
for (const group of all('.switch')) {
  const options = all('button', group);
  for (const button of options) {
    button.onclick = () => {
      options.forEach(b => b.setAttribute('aria-pressed', String(b === button)));
      show(button.getAttribute('aria-controls'));
    };
  }
  options[0].click();
}
const measure = one('#dimension');
const direction = one('#direction .panels');
measure.onchange = () => show(measure.value);
measure.onchange();
direction.setAttribute('aria-live', 'polite');
direction.setAttribute('aria-atomic', 'true');
for (const plot of all('.plot')) {
  const cards = all('.readout', plot.closest('.panel'));
  const buttons = all('.row', plot).map((row, i) => {
    const button = document.createElement('button');
    button.className = 'row';
    button.style.cssText = row.style.cssText;
    button.setAttribute('aria-label', all('h4,p', cards[i]).map(item => item.textContent).join(', '));
    button.append(...row.childNodes);
    row.replaceWith(button);
    button.onclick = () => {
      buttons.forEach((b, n) => {
        b.setAttribute('aria-pressed', String(n === i));
        cards[n].hidden = n !== i;
      });
    };
    return button;
  });
  buttons[Number(plot.dataset.initial)].click();
}
document.documentElement.classList.add('js');
track();
