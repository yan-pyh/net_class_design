const $ = selector => document.querySelector(selector);
$('#switch').port = location.port;
$('.host').textContent = location.host;

const dialog = $('dialog');
$('dialog button').onclick = () => dialog.close();
for (const file of document.querySelectorAll('.list a:not([download])')) {
  file.onclick = async event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    $('#title').textContent = file.firstChild.textContent;
    $('dialog a').href = file.href;
    $('pre').textContent = '读取中…';
    dialog.showModal();
    const controller = new AbortController();
    dialog.onclose = () => controller.abort();
    try {
      const response = await fetch(file.href, {signal: controller.signal});
      if (!response.ok) throw Error();
      $('pre').textContent = await response.text();
    } catch (error) {
      if (!controller.signal.aborted) $('pre').textContent = '文件暂时无法读取，请关闭后重试。';
    }
  };
}

const form = $('form');
const note = $('textarea');
note.oninput = () => $('#count').textContent = note.value.length + ' / 200';
form.onsubmit = async event => {
  event.preventDefault();
  const status = $('[role=status]');
  if (!$('input').value.trim() || !note.value.trim()) {
    status.textContent = '请完整填写昵称和留言。';
    return;
  }
  $('form button').disabled = true;
  status.textContent = '正在提交…';
  try {
    const response = await fetch(form.action, {method:'POST', body:new URLSearchParams(new FormData(form))});
    if (!response.ok) throw Error();
    const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
    const [name, message] = doc.querySelectorAll('dd');
    $('blockquote').textContent = message.textContent;
    $('#reply strong').textContent = '—— ' + name.textContent;
    form.hidden = true;
    $('#reply').hidden = false;
    status.textContent = '✓ 服务器已收到留言';
    $('#reply button').focus();
  } catch {
    status.textContent = '提交失败，内容已保留，请稍后重试。';
  } finally {
    $('form button').disabled = false;
  }
};
$('#reply button').onclick = () => {
  $('#reply').hidden = true;
  $('[role=status]').textContent = '';
  form.hidden = false;
  note.value = '';
  note.oninput();
  note.focus();
};
