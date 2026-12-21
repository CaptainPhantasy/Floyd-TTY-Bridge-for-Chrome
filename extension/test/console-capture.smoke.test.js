import { readFileSync } from 'fs';
import { resolve } from 'path';

const contentScriptSource = readFileSync(
  resolve(__dirname, '../content-script.js'),
  'utf-8'
);
const interceptorsSource = readFileSync(
  resolve(__dirname, '../interceptors-main.js'),
  'utf-8'
);
const backgroundSource = readFileSync(
  resolve(__dirname, '../background.js'),
  'utf-8'
);

describe('console-capture smoke tests', () => {
  it('content-script.js loads without errors', () => {
    expect(() => {
      require('../content-script.js');
    }).not.toThrow();
  });

  it('read_console case exists in tool router', () => {
    expect(contentScriptSource).toContain("case 'read_console':");
    expect(contentScriptSource).toContain('return readConsole(args)');
  });

  it('console capture functions are defined', () => {
    expect(contentScriptSource).toContain('function readConsole(');
    expect(contentScriptSource).toContain('const _consoleBuffer = []');
    expect(contentScriptSource).toContain('const _CONSOLE_BUFFER_MAX = 200');
    expect(contentScriptSource).toContain('const _origConsoleLog = console.log');
    expect(contentScriptSource).toContain('const _origConsoleWarn = console.warn');
    expect(contentScriptSource).toContain('const _origConsoleError = console.error');
  });

  // Regression: the content script used to override console.* in its isolated
  // world, which never sees the page's own calls, so read_console was always empty.
  it('page console output is captured from the main world, not the isolated world', () => {
    expect(contentScriptSource).not.toMatch(/console\.(log|warn|error)\s*=/);
    expect(contentScriptSource).not.toContain('function _isFromExtension(');
    expect(contentScriptSource).toContain("payload.type === 'console'");
    expect(contentScriptSource).toContain('_recordConsole(payload.level, payload.message)');
    expect(contentScriptSource).toContain('function _recordConsole(');
    expect(interceptorsSource).toContain("for (const level of ['log', 'warn', 'error'])");
    expect(interceptorsSource).toContain("notifyExtension({ type: 'console', level, message:");
    expect(interceptorsSource).toContain("window.postMessage({ type: 'TOM_INTERCEPTOR_EVENT', data }, '*')");
    expect(backgroundSource).toContain("payload.type === 'console' && payload.level === 'error'");
  });
});
