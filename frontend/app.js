const form = document.querySelector('#chat-form');
const queryInput = document.querySelector('#query');
const transcript = document.querySelector('#transcript');
const emptyChat = document.querySelector('#empty-chat');
const turns = document.querySelector('#turns');
const examples = [...document.querySelectorAll('[data-question]')];
const modes = [...document.querySelectorAll('input[name="mode"]')];
const inspector = document.querySelector('.inspector');
const modelStatus = document.querySelector('.model-status');
const modelStatusText = document.querySelector('#model-status-text');
const inspectorMode = document.querySelector('#inspector-mode');
const inspectorStatus = document.querySelector('#inspector-status');
const sourceList = document.querySelector('#sources');
const modelInput = document.querySelector('#model-input');
const messages = document.querySelector('#messages');
const requestControls = [document.querySelector('#send'), ...modes, ...examples];
const modeLabels = { pre: 'Before RAG', rag: 'With RAG' };

let latestTurn;
let pending = false;
let inspectionVersion = 0;

function currentMode() {
  return modes.find((input) => input.checked).value;
}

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
  inspector.dataset.retrieval = data && mode === 'rag' ? 'complete' : 'idle';
  inspectorMode.textContent = modeLabels[mode];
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
    const ranks = element('p', 'source-ranks', [
      source.bm25 ? 'BM25 #' + source.bm25.rank : 'BM25 —',
      source.semantic ? 'Chroma #' + source.semantic.rank : 'Chroma —',
      'RRF ' + source.rrf.score.toFixed(4),
    ].join(' · '));
    card.append(heading, ranks, element('p', 'source-text', source.text));
    sourceList.append(card);
  });

  for (const message of data.messages) {
    const block = element('div', 'prompt-message');
    block.append(element('strong', '', message.role), element('pre', '', message.content));
    messages.append(block);
  }
}

function showResponseContext(data) {
  let status = 'Retrieval was skipped. The model input has no company passages.';
  if (data.mode === 'rag') {
    const count = data.sources.length;
    status = count
      ? count + (count === 1 ? ' passage added' : ' passages added') + ' to the model input.'
      : 'The retrieval stages ran. No passage met the candidate rules.';
  }
  setInspector(data.mode, status, data);
}

async function requestReply(turn) {
  const mode = currentMode();
  const reply = element('div', 'reply ' + mode);
  const label = element('p', 'reply-label', modeLabels[mode]);
  const answer = element('p', 'reply-text', 'Working…');
  reply.append(label, answer);
  turn.node.append(reply);
  setInspector(mode, mode === 'rag' ? 'Retrieving company passages…' : 'Preparing baseline input…');
  const requestInspection = ++inspectionVersion;
  const focusedControl = document.activeElement;
  pending = true;
  requestControls.forEach((control) => { control.disabled = true; });
  scrollChat();

  let followReply = true;
  const isNearBottom = () => transcript.scrollHeight - transcript.scrollTop - transcript.clientHeight < 32;
  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: turn.query, mode }),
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
      if (window.matchMedia('(max-width: 760px)').matches) inspector.scrollIntoView();
      document.querySelector('#inspector-title').focus({ preventScroll: true });
    });
    reply.append(inspect);
    if (inspectionVersion === requestInspection) showResponseContext(data);
  } catch (error) {
    followReply = isNearBottom();
    answer.textContent = error.name === 'TimeoutError'
      ? 'The request timed out. Try again after the local models load.'
      : error.message || 'Check that the local server is running and try again.';
    reply.classList.add('reply-error');
    if (inspectionVersion === requestInspection) {
      setInspector(mode, 'This request did not complete.');
    }
  } finally {
    pending = false;
    requestControls.forEach((control) => { control.disabled = false; });
    if (document.activeElement === document.body && requestControls.includes(focusedControl)) {
      focusedControl.focus({ preventScroll: true });
    }
    if (followReply) scrollChat();
  }
}

function sendQuestion(question) {
  if (pending || !question) return;
  emptyChat.hidden = true;
  const node = element('article', 'turn');
  node.append(element('p', 'question', question));
  turns.append(node);
  latestTurn = { query: question, node };
  requestReply(latestTurn);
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

for (const input of modes) {
  input.addEventListener('change', () => {
    if (pending || !input.checked) return;
    if (latestTurn) {
      requestReply(latestTurn);
    } else {
      setInspector(input.value, input.value === 'rag'
        ? 'Ask a question to retrieve passages from the company knowledge base.'
        : 'Before RAG skips retrieval. Ask a question to inspect the model input.');
    }
  });
}
