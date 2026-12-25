/**
 * BharatOne - ESLint Configuration
 *
 * JavaScript and React code quality,
 * React Hooks validation and coding standards.
 */

import js from "@eslint/js";
import globals from "globals";
import react from "eslint-plugin-react";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";


// =====================================
// ESLINT CONFIGURATION
// =====================================

export default [

  // Ignore generated files and dependencies

  {
    ignores: [
      "dist/**",
      "node_modules/**",
      "coverage/**",
      "build/**",
    ],
  },


  // JavaScript recommended rules

  js.configs.recommended,


  // React application configuration

  {
    files: ["**/*.{js,jsx}"],

    languageOptions: {

      ecmaVersion: "latest",

      sourceType: "module",

      globals: {
        ...globals.browser,
      },

      parserOptions: {
        ecmaFeatures: {
          jsx: true,
        },
      },

    },


    // React plugins

    plugins: {
      "react": react,
      "react-hooks": reactHooks,
      "react-refresh": reactRefresh,
    },


    // Code quality rules

    rules: {

      ...reactHooks.configs.recommended.rules,
      "react/jsx-uses-vars": "error",


      // React Fast Refresh

      "react-refresh/only-export-components": [
        "warn",
        {
          allowConstantExport: true,
        },
      ],


      // Unused variables

      "no-unused-vars": [
        "error",
        {
          varsIgnorePattern: "^[A-Z_]",
          argsIgnorePattern: "^_",
          caughtErrorsIgnorePattern: "^_",
        },
      ],


      // JavaScript best practices

      "no-var": "error",

      "prefer-const": "error",

      "eqeqeq": ["error", "always"],

      "no-duplicate-imports": "error",

      "no-debugger": "error",

      "no-eval": "error",

      "no-implied-eval": "error",

      "no-alert": "warn",

      "no-console": [
        "warn",
        {
          allow: ["warn", "error"],
        },
      ],


      // Code formatting

      "semi": ["error", "always"],

      "quotes": [
        "error",
        "double",
        {
          avoidEscape: true,
          allowTemplateLiterals: true,
        },
      ],

      "no-trailing-spaces": "error",

      "eol-last": ["error", "always"],

    },

  },


  // Node.js configuration files

  {
    files: [
      "vite.config.js",
      "eslint.config.js",
    ],

    languageOptions: {
      globals: {
        ...globals.node,
      },
    },

  },


  // Test environment

  {
    files: [
      "**/*.test.{js,jsx}",
      "**/*.spec.{js,jsx}",
    ],

    languageOptions: {
      globals: {
        describe: "readonly",
        it: "readonly",
        test: "readonly",
        expect: "readonly",
        beforeEach: "readonly",
        afterEach: "readonly",
        beforeAll: "readonly",
        afterAll: "readonly",
        vi: "readonly",
      },
    },

  },

];
