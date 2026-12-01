const form = document.querySelector('#search-form');
const result = document.querySelector('#result');
const button = form.querySelector('button');

function showResult(title, message) {
  const heading = document.createElement('h2');
  const paragraph = document.createElement('p');
  heading.textContent = title;
  paragraph.textContent = message;
  result.replaceChildren(heading, paragraph);
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const query = form.elements.query.value.trim();
  if (!query) {
    showResult('Enter a question', 'Please type a question before searching.');
    return;
  }
  button.disabled = true;
  result.setAttribute('aria-busy', 'true');
  showResult('Searching…', 'Waiting for the local backend.');
  try {
    const response = await fetch('/api/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query }),
      signal: AbortSignal.timeout(15000),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Search failed.');
    showResult(data.status === 'not_configured' ? 'Backend connected' : 'Answer', data.answer);
  } catch (error) {
    showResult('Unable to search', error.message || 'Check that the local server is running.');
  } finally {
    button.disabled = false;
    result.setAttribute('aria-busy', 'false');
  }
});
