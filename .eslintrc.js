module.exports = {
  root: true,
  env: {
    node: true,
    'vue/setup-compiler-macros': true   // 让 ESLint 识别 <script setup> 中的宏
  },
  extends: [
    'plugin:vue/vue3-essential',
    'eslint:recommended'
  ],
  parserOptions: {
    parser: '@babel/eslint-parser'
  },
  rules: {
    'vue/multi-word-component-names': 'off',
    'no-console': 'off',
    'no-debugger': process.env.NODE_ENV === 'production' ? 'warn' : 'off'
  }
}