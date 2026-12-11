// Every user-visible string in the app lives here. Components never hold English text.
// Adding a language means adding a file with the same keys (decision: language-agnostic UI).

export const en = {
  brand: 'ProntoVoilà',

  nav: {
    label: 'Main',
    forms: 'Forms',
    privacy: 'Privacy',
    signOut: 'Sign out',
  },

  signIn: {
    title: 'Sign in',
    intro: 'Your forms are private to your account.',
    email: 'Email',
    password: 'Password, 12 characters or more',
    submit: 'Sign in',
    working: 'Working…',
    createTitle: 'Create an account',
    createIntro: 'An email and a password. Nothing else.',
    createSubmit: 'Create account',
    switchToCreate: 'Create an account',
    switchToSignIn: 'I already have an account',
    failed: 'Sign in failed. Please try again.',
    demoIntro: 'Try the app with sample forms. The data is fictional and resets on every visit.',
    demoButton: 'Try the demo',
  },

  forms: {
    title: 'Your forms',
    empty: 'No forms yet. Add one to start.',
    drop: 'Drop a file here, or choose one',
    dropHint: 'Any file type, up to 20 MB. Fillable PDFs can be exported.',
    uploading: 'Uploading…',
    tooLarge: 'That file is larger than 20 MB.',
    uploadFailed: 'Upload failed. Please try again.',
    status: {
      uploaded: 'Waiting',
      detecting: 'Reading',
      ready: 'Ready',
      error: 'Unreadable',
    },
    statusHelp: {
      uploaded: 'Waiting to be read',
      detecting: 'Usually under a minute',
      ready: 'Ready to fill in',
      error: 'Delete it, or try another file',
    },
  },

  review: {
    back: 'Back',
    notFound: 'This form was not found.',
    loading: 'Loading…',
    summary: '{filled} of {total} filled',
    saved: 'Saved',
    unsaved: 'Unsaved changes',
    save: 'Save',
    saving: 'Saving…',
    saveFailed: 'Could not save. Your changes are still here.',
    needsYou: 'Needs you',
    noFields: 'No fields were found in this file.',
    fieldHint: 'We never fill in a value for you.',
    pageLabel: 'Page {page}',
    exportButton: 'Export filled PDF',
    exporting: 'Preparing your PDF…',
    exportNotAvailable: 'Export is only available for fillable PDF forms.',
    exportFailed: 'Could not create the PDF. Please try again.',
    deleteButton: 'Delete form',
    deleteTitle: 'Delete this form?',
    deleteBody: 'The form, its saved values and its stored file are removed. This cannot be undone.',
    deleteConfirm: 'Delete form',
    cancel: 'Cancel',
    deleteFailed: 'Could not delete this form.',
  },

  errors: {
    generic: 'Something went wrong. Please try again.',
  },

} as const;

export type Messages = typeof en;
