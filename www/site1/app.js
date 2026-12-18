const $ = selector => document.querySelector(selector);
$('#switch').port = location.port;
$('.host').textContent = location.host;
const path = $('#path'), form = $('form');
const output = $('pre'), statusLine = $('#status');
let pending, headers = [], body = '', copyTimer;

function select(button) {
  for (const item of button.parentElement.children)
    item.setAttribute('aria-pressed', item === button);
}

function display() {
  clearTimeout(copyTimer);
  $('#copy').textContent = '复制';
  output.replaceChildren();
  if ($('.views button:last-child').matches('[aria-pressed=true]')) {
    output.textContent = body;
  } else {
    for (const [key, value] of headers) {
      const label = document.createElement('span');
      label.textContent = key + ':';
      output.append(label, ' ' + value + '\n');
    }
  }
  output.scrollTop = 0;
  $('#copy').hidden = !output.textContent;
}

$('.views').onclick = event => {
  if (event.target.tagName !== 'BUTTON') return;
  select(event.target);
  display();
};

$('#copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText(output.textContent);
    $('#copy').textContent = '已复制';
  } catch {
    getSelection().selectAllChildren(output);
    $('#copy').textContent = '已选中，请手动复制';
  }
  copyTimer = setTimeout(() => $('#copy').textContent = '复制', 2400);
};

function reset(message) {
  pending?.abort();
  statusLine.className = 'pending';
  statusLine.textContent = message;
  $('#hint').textContent = body = '';
  headers = [];
  $('#open').hidden = true;
  $('.rule').hidden = true;
  display();
}

async function send() {
  const post = !form.hidden;
  const target = path.value.trim() || '/';
  if (!/^\/(?!\/)/.test(target) || /[\\#]/.test(target)) {
    path.setCustomValidity('请填写本机路径，例如 /files/notes.txt');
    path.reportValidity();
    return;
  }
  const url = new URL(target, location.origin);
  if (url.origin !== location.origin) return;
  reset('发送中…');
  const controller = pending = new AbortController();
  const method = post ? 'POST' : 'GET';
  $('#route').textContent = method + ' ' + url.pathname + url.search + ' HTTP/1.1';
  for (const link of document.querySelectorAll('nav a')) {
    if (link.href === url.href) link.setAttribute('aria-current', 'true');
    else link.removeAttribute('aria-current');
  }
  try {
    const response = await fetch(url, {
      method, cache:'no-store', signal:controller.signal,
      body: post ? new URLSearchParams(new FormData(form)) : undefined
    });
    const type = response.headers.get('content-type') || '';
    const text = /^(text\/|application\/(json|javascript)|image\/svg)/.test(type)
      ? await response.text() : '二进制文件，请打开页面查看或下载。';
    if (controller.signal.aborted) return;
    statusLine.textContent = (response.redirected ? '301 → ' : '') + response.status + ' ' + response.statusText;
    statusLine.className = response.ok ? '' : 'warn';
    $('#open').hidden = post;
    $('#open').href = url;
    $('#hint').textContent = response.redirected
      ? '已跳转到 ' + new URL(response.url).pathname + '，下方显示最终响应。'
      : ({403:'该目录不允许访问。',404:'这个路径下没有文件。'})[response.status] || '';
    $('.rule').hidden = false;
    if (response.ok && !response.redirected) {
      $('#hint').textContent = post ? '表单已收到，仅回显本次提交。'
        : url.pathname === '/files/' ? '目录读取成功，可打开页面浏览文件。' : '请求成功。';
    }
    headers = Array.from(response.headers);
    body = text;
    if (post && response.ok) {
      const doc = new DOMParser().parseFromString(text, 'text/html');
      body = Array.from(doc.querySelectorAll('dt'), el => el.textContent + '：' + el.nextElementSibling.textContent).join('\n');
      select($('.views button:last-child'));
    }
    display();
  } catch {
    if (controller.signal.aborted) return;
    statusLine.textContent = '请求失败';
    statusLine.className = 'warn';
    $('#hint').textContent = '请检查本地服务器是否运行，然后重新发送。';
  }
}

function submit() {
  if (!form.hidden && !form.reportValidity()) return;
  send();
  if (matchMedia('(max-width:900px)').matches)
    $('.console').scrollIntoView({block:'nearest'});
}

path.oninput = () => {
  path.setCustomValidity('');
  $('nav [aria-current]')?.removeAttribute('aria-current');
};
path.onkeydown = event => {
  if (event.key === 'Enter' && !event.isComposing) submit();
};
$('#retry').onclick = submit;
form.onsubmit = event => { event.preventDefault(); submit(); };

$('nav').onclick = event => {
  const link = event.target.closest('a');
  if (!link || event.ctrlKey || event.metaKey || event.shiftKey) return;
  event.preventDefault();
  path.value = link.pathname;
  path.oninput();
  submit();
};

$('.tabs').onclick = event => {
  const button = event.target;
  if (button.tagName !== 'BUTTON' || button.matches('[aria-pressed=true]')) return;
  select(button);
  const post = button === $('.tabs').lastElementChild;
  form.hidden = !post;
  $('#retry').hidden = post;
  $('nav').hidden = path.readOnly = post;
  path.setCustomValidity('');
  select($('.views button'));
  $('.views').lastElementChild.textContent = post ? '表单回显' : '响应正文';
  if (post) {
    path.dataset.previous = path.value;
    path.value = '/submit';
    reset('等待提交');
    $('#route').textContent = 'POST /submit HTTP/1.1';
    $('#hint').textContent = '提交后可以查看服务器回显的昵称和内容。';
    $('form input').focus();
  } else {
    path.value = path.dataset.previous || '/files/';
    send();
  }
};
send();
