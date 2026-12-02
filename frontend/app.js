const form = document.querySelector('#chat-form');
const queryInput = document.querySelector('#query');
const transcript = document.querySelector('#transcript');
const emptyChat = document.querySelector('#empty-chat');
const turns = document.querySelector('#turns');
const examples = [...document.querySelectorAll('[data-question]')];
const inspector = document.querySelector('.inspector');
const modelStatus = document.querySelector('.model-status');
const modelStatusText = document.querySelector('#model-status-text');
const inspectorMode = document.querySelector('#inspector-mode');
const inspectorStatus = document.querySelector('#inspector-status');
const sourceSection = document.querySelector('#source-section');
const retrievalMethod = document.querySelector('#retrieval-method');
const sourceList = document.querySelector('#sources');
const modelInput = document.querySelector('#model-input');
const messages = document.querySelector('#messages');
const requestControls = [document.querySelector('#send'), ...examples];
const modeLabels = { pre: 'Before RAG', rag: 'With RAG' };

let pending = false;
let inspectionVersion = 0;

function element(tag, className, content) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (content !== undefined) node.textContent = content;
  return node;
}

function scrollChat() {
  transcript.scrollTop = transcript.scrollHeight;
}

function setInspector(mode, status, data) {
  retrievalMethod.hidden = mode === 'pre';
  sourceSection.hidden = !data?.sources.length;
  inspectorMode.textContent = modeLabels[mode];
  inspectorMode.hidden = false;
  inspectorStatus.textContent = status;
  sourceList.replaceChildren();
  messages.replaceChildren();
  modelInput.hidden = !data;
  if (!data) return;

  data.sources.forEach((source, index) => {
    const card = element('details', 'source');
    card.open = index === 0;
    const heading = element('summary');
    heading.append(
      element('span', 'source-number', String(source.rrf.rank)),
      element('span', 'source-title', source.title),
    );
    const ranks = element('dl', 'source-ranks');
    const metrics = [
      ['BM25 rank', source.bm25?.rank ?? '—'],
      ['Chroma rank', source.semantic?.rank ?? '—'],
      ['RRF score', source.rrf.score.toFixed(4)],
    ];
    for (const [name, value] of metrics) {
      const metric = element('div');
      metric.append(element('dt', '', name), element('dd', '', value));
      ranks.append(metric);
    }
    card.append(heading, element('p', 'source-text', source.text), ranks);
    sourceList.append(card);
  });

  for (const message of data.messages) {
    const block = element('div', 'prompt-message');
    block.append(element('strong', '', message.role), element('pre', '', message.content));
    messages.append(block);
  }
}

function showResponseContext(data) {
  let status = 'The model received the question and general instructions. This mode skips company search.';
  if (data.mode === 'rag') {
    const count = data.sources.length;
    status = count
      ? count + (count === 1 ? ' passage added' : ' passages added') + ' to the model input.'
      : 'Search ran, but no company passage qualified for the model input.';
  }
  setInspector(data.mode, status, data);
}

async function requestReply(question, replies, mode, requestInspection) {
  const reply = element('div', 'reply ' + mode);
  const label = element('h3', 'reply-label', modeLabels[mode]);
  const answer = element('p', 'reply-text', 'Generating answer…');
  reply.append(label, answer);
  replies.append(reply);

  const isNearBottom = () => transcript.scrollHeight - transcript.scrollTop - transcript.clientHeight < 32;
  let followReply;
  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: question, mode }),
      signal: AbortSignal.timeout(180_000),
    });
    const data = await response.json();
    if (!response.ok) {
      if (data.component === 'model') {
        modelStatus.dataset.state = 'unavailable';
        modelStatusText.textContent = 'Ollama unavailable';
      }
      throw new Error(data.error || 'The server could not answer.');
    }
    followReply = isNearBottom();
    if (data.status === 'preview') {
      label.append(element('span', 'preview-tag', 'Preview'));
      modelStatus.dataset.state = 'preview';
      modelStatusText.textContent = 'Preview mode';
    } else {
      modelStatus.dataset.state = 'connected';
      modelStatusText.textContent = 'Local model connected';
    }
    answer.textContent = data.answer;
    const inspect = element('button', 'inspect-reply', 'Inspect input');
    inspect.type = 'button';
    inspect.addEventListener('click', () => {
      inspectionVersion++;
      showResponseContext(data);
      if (window.matchMedia('(max-width: 959px)').matches) inspector.scrollIntoView();
      document.querySelector('#inspector-title').focus({ preventScroll: true });
    });
    reply.append(inspect);
    if (mode === 'rag' && inspectionVersion === requestInspection) showResponseContext(data);
  } catch (error) {
    followReply = isNearBottom();
    answer.textContent = error.name === 'TimeoutError'
      ? 'The request timed out. Try again after the local models load.'
      : error.message || 'Check that the local server is running and try again.';
    reply.classList.add('reply-error');
    if (mode === 'rag' && inspectionVersion === requestInspection) {
      setInspector(mode, 'This request did not complete.');
    }
  } finally {
    if (followReply) scrollChat();
  }
}

async function sendQuestion(question) {
  if (pending || !question) return;
  emptyChat.hidden = true;
  const node = element('article', 'turn');
  const replies = element('div', 'replies');
  node.append(element('p', 'question', question), replies);
  turns.append(node);

  const focusedControl = document.activeElement;
  const requestInspection = ++inspectionVersion;
  pending = true;
  requestControls.forEach((control) => { control.disabled = true; });
  setInspector('rag', 'Retrieving company passages…');

  try {
    const requests = Object.keys(modeLabels).map((mode) =>
      requestReply(question, replies, mode, requestInspection));
    scrollChat();
    await Promise.all(requests);
  } finally {
    pending = false;
    requestControls.forEach((control) => { control.disabled = false; });
    if (document.activeElement === document.body && requestControls.includes(focusedControl)) {
      focusedControl.focus({ preventScroll: true });
    }
  }
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  const question = queryInput.value.trim();
  if (!question || pending) return;
  queryInput.value = '';
  sendQuestion(question);
});

for (const button of examples) {
  button.addEventListener('click', () => sendQuestion(button.dataset.question));
}
