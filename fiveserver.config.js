const { execFileSync } = require('node:child_process');
const { watch } = require('node:fs');
const path = require('node:path');

function refreshBlog() {
  try {
    execFileSync('python', ['scripts/update_blog.py'], { cwd: __dirname, stdio: 'inherit' });
  } catch (error) {
    console.error('No se pudo actualizar el blog.', error.message);
  }
}

refreshBlog();
let pending;
watch(path.join(__dirname, 'docs/blog'), { recursive: true, persistent: false }, (_, file) => {
  if (file === 'index.html') return;
  clearTimeout(pending);
  pending = setTimeout(refreshBlog, 250);
});

module.exports = {
  root: 'docs',
  open: 'index.html',
};
