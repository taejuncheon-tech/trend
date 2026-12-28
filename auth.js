/* 사이트 로그인 화면
 * AUTH_CODE: setup-login.html 에서 만든 코드 한 줄을 넣는다. 비어 있으면 로그인 없이 열린다.
 * 비밀번호는 저장하지 않는다 (PBKDF2-SHA256 해시만 저장).
 */
(function () {
  var AUTH_CODE = 'v1:310000:W3LdlAm4Qlb/6QHcc0Ghbw==:0+PlBBawfQ00ndMnul6HA1n26hXlqpbqFaWnqDRz/mU=';
  var DAYS = 30;
  var KEY = 'trend_auth_v1';

  if (!AUTH_CODE) return;
  var parts = AUTH_CODE.split(':'); // v1:반복횟수:salt:hash
  if (parts.length !== 4 || parts[0] !== 'v1') return;
  var ITER = parseInt(parts[1], 10), SALT = parts[2], HASH = parts[3];

  function valid() {
    try {
      var s = JSON.parse(localStorage.getItem(KEY) || 'null');
      return s && s.h === HASH && s.exp > Date.now();
    } catch (e) { return false; }
  }
  if (valid()) return;

  var root = document.documentElement;
  root.classList.add('auth-locked');
  var st = document.createElement('style');
  st.textContent =
    'html.auth-locked body>*:not(#auth-gate){display:none!important}' +
    'html.auth-locked body{overflow:hidden}' +
    '#auth-gate{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;background:#2B2D5C;z-index:99999;font-family:Pretendard,"Apple SD Gothic Neo",sans-serif}' +
    '#auth-gate form{background:#FBF9F5;color:#2B2620;width:min(340px,90vw);padding:30px 28px;border-radius:14px;box-shadow:0 20px 60px rgba(0,0,0,.35)}' +
    '#auth-gate h1{font-size:20px;margin:0 0 4px}#auth-gate p{font-size:13px;color:#7A7064;margin:0 0 20px}' +
    '#auth-gate label{display:block;font-size:13px;font-weight:600;margin:12px 0 6px}' +
    '#auth-gate input{width:100%;box-sizing:border-box;font:inherit;font-size:15px;padding:10px 12px;border:1px solid #D8D0C4;border-radius:8px;background:#fff}' +
    '#auth-gate input:focus{outline:2px solid #2B2D5C;outline-offset:1px}' +
    '#auth-gate button{margin-top:20px;width:100%;font:inherit;font-size:15px;font-weight:600;padding:11px;border:0;border-radius:8px;background:#2B2D5C;color:#fff;cursor:pointer}' +
    '#auth-gate button:disabled{opacity:.6;cursor:wait}' +
    '#auth-gate .err{color:#C2334D;font-size:13px;min-height:18px;margin-top:10px}';
  document.head.appendChild(st);

  function b64(buf) { return btoa(String.fromCharCode.apply(null, new Uint8Array(buf))); }
  function unb64(s) { return Uint8Array.from(atob(s), function (c) { return c.charCodeAt(0); }); }
  function derive(id, pw) {
    var enc = new TextEncoder();
    return crypto.subtle.importKey('raw', enc.encode(id.trim() + '\n' + pw), 'PBKDF2', false, ['deriveBits'])
      .then(function (k) {
        return crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: unb64(SALT), iterations: ITER }, k, 256);
      }).then(b64);
  }

  function mount() {
    var gate = document.createElement('div');
    gate.id = 'auth-gate';
    gate.innerHTML =
      '<form autocomplete="on"><h1>SNS 트렌드 아카이브</h1><p>팀원만 볼 수 있어요. 로그인해 주세요.</p>' +
      '<label for="auth-id">아이디</label><input id="auth-id" name="username" autocomplete="username" required>' +
      '<label for="auth-pw">비밀번호</label><input id="auth-pw" name="password" type="password" autocomplete="current-password" required>' +
      '<button type="submit">로그인</button><div class="err" role="alert"></div></form>';
    document.body.appendChild(gate);
    var form = gate.querySelector('form'), btn = gate.querySelector('button'), err = gate.querySelector('.err');
    gate.querySelector('#auth-id').focus();
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      btn.disabled = true; err.textContent = '';
      derive(form.username.value, form.password.value).then(function (h) {
        if (h === HASH) {
          localStorage.setItem(KEY, JSON.stringify({ h: HASH, exp: Date.now() + DAYS * 864e5 }));
          gate.remove(); root.classList.remove('auth-locked');
          window.dispatchEvent(new Event('resize'));
        } else {
          err.textContent = '아이디 또는 비밀번호가 맞지 않아요.';
          btn.disabled = false; form.password.select();
        }
      }).catch(function () { err.textContent = '이 브라우저에서는 로그인할 수 없어요.'; btn.disabled = false; });
    });
  }
  if (document.body) mount(); else document.addEventListener('DOMContentLoaded', mount);
})();
