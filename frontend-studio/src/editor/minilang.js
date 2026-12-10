// MiniLang language support for Monaco: syntax highlighting, brackets, auto-indent, themes.
export const LANG_ID = 'minilang'

const keywords = ['let', 'const', 'fn', 'return', 'if', 'else', 'while', 'for', 'break', 'continue', 'try', 'catch', 'throw']
const builtins = ['print', 'len', 'push', 'pop', 'str', 'int', 'float', 'typeof', 'abs', 'sqrt', 'floor', 'min', 'max']

export function registerMiniLang(monaco) {
  if (!monaco.languages.getLanguages().some((l) => l.id === LANG_ID)) {
    monaco.languages.register({ id: LANG_ID, extensions: ['.ml'], aliases: ['MiniLang'] })

    monaco.languages.setMonarchTokensProvider(LANG_ID, {
      keywords,
      builtins,
      constants: ['true', 'false', 'null'],
      tokenizer: {
        root: [
          [/\/\/.*$/, 'comment'],
          [/\/\*/, 'comment', '@comment'],
          [/"/, 'string', '@string'],
          [/\d+\.\d+/, 'number.float'],
          [/\d+/, 'number'],
          [/[a-zA-Z_]\w*(?=\s*\()/, { cases: { '@keywords': 'keyword', '@builtins': 'support.function', '@default': 'entity.name.function' } }],
          [/[a-zA-Z_]\w*/, { cases: { '@keywords': 'keyword', '@constants': 'constant', '@default': 'identifier' } }],
          [/[{}()[\]]/, '@brackets'],
          [/[+\-*/%=<>!&|]+/, 'operator'],
        ],
        comment: [
          [/[^/*]+/, 'comment'],
          [/\*\//, 'comment', '@pop'],
          [/[/*]/, 'comment'],
        ],
        string: [
          [/[^\\"]+/, 'string'],
          [/\\./, 'string.escape'],
          [/"/, 'string', '@pop'],
        ],
      },
    })

    monaco.languages.setLanguageConfiguration(LANG_ID, {
      comments: { lineComment: '//', blockComment: ['/*', '*/'] },
      brackets: [['{', '}'], ['[', ']'], ['(', ')']],
      autoClosingPairs: [
        { open: '{', close: '}' }, { open: '[', close: ']' }, { open: '(', close: ')' },
        { open: '"', close: '"', notIn: ['string', 'comment'] },
      ],
      surroundingPairs: [{ open: '{', close: '}' }, { open: '[', close: ']' }, { open: '(', close: ')' }, { open: '"', close: '"' }],
      indentationRules: {
        increaseIndentPattern: /^.*\{[^}"']*$/,
        decreaseIndentPattern: /^\s*\}/,
      },
      onEnterRules: [
        { beforeText: /^\s*\/\*(?!\/)([^*]|\*(?!\/))*$/, action: { indentAction: monaco.languages.IndentAction.None, appendText: ' * ' } },
      ],
    })
  }

  monaco.editor.defineTheme('minilang-dark', {
    base: 'vs-dark', inherit: true,
    rules: [
      { token: 'keyword', foreground: 'BBABFA', fontStyle: 'bold' },
      { token: 'support.function', foreground: '5ED6A6' },
      { token: 'entity.name.function', foreground: 'F2B84B' },
      { token: 'constant', foreground: 'F2B84B' },
      { token: 'number', foreground: 'FF9E7A' },
      { token: 'number.float', foreground: 'FF9E7A' },
      { token: 'string', foreground: '9DDAB5' },
      { token: 'string.escape', foreground: '5ED6A6' },
      { token: 'comment', foreground: '8C9994', fontStyle: 'italic' },
      { token: 'operator', foreground: 'B7C0D8' },
      { token: 'identifier', foreground: 'E1E6DD' },
    ],
    colors: {
      'editor.background': '#171A1B', 'editor.foreground': '#E1E6DD',
      'editorLineNumber.foreground': '#73817D', 'editorLineNumber.activeForeground': '#9AA5C4',
      'editor.lineHighlightBackground': '#1D2222', 'editorGutter.background': '#171A1B',
      'editor.selectionBackground': '#2F3C66', 'editorCursor.foreground': '#BBABFA',
    },
  })

  monaco.editor.defineTheme('minilang-light', {
    base: 'vs', inherit: true,
    rules: [
      { token: 'keyword', foreground: '3D5AD6', fontStyle: 'bold' },
      { token: 'support.function', foreground: '12805A' },
      { token: 'entity.name.function', foreground: '9A5B00' },
      { token: 'constant', foreground: '9A5B00' },
      { token: 'number', foreground: 'B8471C' },
      { token: 'number.float', foreground: 'B8471C' },
      { token: 'string', foreground: '3F7A24' },
      { token: 'string.escape', foreground: '12805A' },
      { token: 'comment', foreground: '8A91A3', fontStyle: 'italic' },
      { token: 'operator', foreground: '48506A' },
      { token: 'identifier', foreground: '1D2230' },
    ],
    colors: {
      'editor.background': '#FFFFFF', 'editor.foreground': '#1D2230',
      'editorLineNumber.foreground': '#7A827D', 'editorLineNumber.activeForeground': '#5C6378',
      'editor.lineHighlightBackground': '#F6F5F2', 'editorGutter.background': '#FFFFFF',
    },
  })
}
