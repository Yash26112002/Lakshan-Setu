// Patient-facing strings in Punjabi (Gurmukhi).
// TODO verify: every string below was written without a native reader and must be
// checked by a Punjabi speaker before real patients use it.
import type { Strings } from "./hi";

export const pa: Strings = {
  app: {
    tapToHear: "ਆਵਾਜ਼ ਸੁਣਨ ਲਈ ਇੱਥੇ ਦਬਾਓ", // TODO verify
    number: "ਨੰਬਰ", // TODO verify
    newPatient: "ਨਵਾਂ ਮਰੀਜ਼", // TODO verify
    newPatientConfirm: "ਹਾਂ, ਨਵਾਂ ਮਰੀਜ਼", // TODO verify
    doctorReading: "ਡਾਕਟਰ ਸਾਹਿਬ ਤੁਹਾਡੀ ਗੱਲ ਪੜ੍ਹ ਰਹੇ ਹਨ। ਥੋੜ੍ਹਾ ਇੰਤਜ਼ਾਰ ਕਰੋ।", // TODO verify
    stepsLabel: "ਤੁਹਾਡੀ ਵਿਜ਼ਿਟ ਦੇ ਪੜਾਅ", // TODO verify
    steps: ["ਨਾਂ", "ਤਕਲੀਫ਼", "ਡਾਕਟਰ", "ਦਵਾਈ"], // TODO verify
    voiceOff: "Voice needs a Sarvam key. You can type instead.",
  },
  signup: {
    intro: "ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਆਪਣਾ ਨਾਂ ਅਤੇ ਉਮਰ ਦੱਸੋ। ਫਿਰ ਆਪਣੀ ਤਕਲੀਫ਼ ਬੋਲ ਕੇ ਦੱਸੋ।", // TODO verify
    title: "ਸਤ ਸ੍ਰੀ ਅਕਾਲ", // TODO verify
    subtitle: "ਆਪਣਾ ਨਾਂ ਅਤੇ ਉਮਰ ਦੱਸੋ। ਫਿਰ ਆਪਣੀ ਤਕਲੀਫ਼ ਬੋਲ ਕੇ ਦੱਸੋ।", // TODO verify
    listen: "ਸੁਣੋ", // TODO verify
    nameLabel: "ਤੁਹਾਡਾ ਨਾਂ", // TODO verify
    namePlaceholder: "ਜਿਵੇਂ: ਕਮਲਾ ਦੇਵੀ", // TODO verify
    nameError: "ਆਪਣਾ ਨਾਂ ਲਿਖੋ ਜਾਂ ਬੋਲੋ।", // TODO verify
    ageError: "ਉਮਰ ਲਿਖੋ (0 ਤੋਂ 120 ਸਾਲ)।", // TODO verify
    dictationStop: "ਰੁਕੋ", // TODO verify
    dictationStart: "ਨਾਂ ਬੋਲ ਕੇ ਲਿਖੋ", // TODO verify
    ageLabel: "ਉਮਰ (ਸਾਲ)", // TODO verify
    ageDown: "ਉਮਰ ਇੱਕ ਘੱਟ", // TODO verify
    ageUp: "ਉਮਰ ਇੱਕ ਵੱਧ", // TODO verify
    sexLegend: "ਤੁਸੀਂ ਹੋ", // TODO verify
    optional: "(ਜੇ ਚਾਹੋ)", // TODO verify
    sexes: { F: "ਔਰਤ", M: "ਮਰਦ", O: "ਹੋਰ" }, // TODO verify
    serverError: "ਸਰਵਰ ਨਾਲ ਜੁੜ ਨਹੀਂ ਸਕੇ। ਇੰਟਰਨੈੱਟ ਦੇਖ ਕੇ ਫਿਰ ਦਬਾਓ।", // TODO verify
    next: "ਅੱਗੇ ਵਧੋ", // TODO verify
    privacy: "ਤੁਹਾਡੀ ਗੱਲ ਸਿਰਫ਼ ਡਾਕਟਰ ਲਈ ਹੈ।", // TODO verify
    cleanName: (spoken: string): string =>
      spoken
        .replace(/[।.,]/g, "")
        .replace(/^(ਮੇਰਾ ਨਾਂ|ਮੇਰਾ ਨਾਮ|ਨਾਂ|ਨਾਮ)\s*/, "")
        .replace(/\s*(ਹੈ|ਹਾਂ)$/, "")
        .trim(), // TODO verify
  },
  record: {
    greeting: (name: string, token: number): string =>
      `ਸਤ ਸ੍ਰੀ ਅਕਾਲ ${name} ਜੀ। ਤੁਹਾਡਾ ਨੰਬਰ ${token} ਹੈ। ਮਾਈਕ ਦਬਾਓ ਅਤੇ ਆਪਣੀ ਤਕਲੀਫ਼ ਦੱਸੋ।`, // TODO verify
    title: (name: string): string => `${name} ਜੀ, ਆਪਣੀ ਤਕਲੀਫ਼ ਦੱਸੋ`, // TODO verify
    subtitle: "ਜਿਵੇਂ ਘਰ ਵਿੱਚ ਬੋਲਦੇ ਹੋ, ਉਸੇ ਤਰ੍ਹਾਂ ਬੋਲੋ।", // TODO verify
    sent: "ਤੁਹਾਡੀ ਗੱਲ ਡਾਕਟਰ ਸਾਹਿਬ ਤੱਕ ਪਹੁੰਚ ਗਈ ਹੈ। ਸਕਰੀਨ ਦੇ ਕੋਲ ਰਹੋ, ਡਾਕਟਰ ਸਾਹਿਬ ਕੁਝ ਪੁੱਛ ਸਕਦੇ ਹਨ।", // TODO verify
    sendError: "ਭੇਜ ਨਹੀਂ ਸਕੇ। ਇੰਟਰਨੈੱਟ ਦੇਖ ਕੇ ਫਿਰ ਦਬਾਓ।", // TODO verify
    serverError: "ਸਰਵਰ ਨਾਲ ਸੰਪਰਕ ਨਹੀਂ ਹੋ ਰਿਹਾ। ਫਿਰ ਬੋਲੋ।", // TODO verify
    micError: (code: string): string =>
      `ਮਾਈਕ ਨਹੀਂ ਚੱਲਿਆ (${code})। ਹੇਠਾਂ ਲਿਖ ਕੇ ਦੱਸੋ, ਜਾਂ ਬ੍ਰਾਊਜ਼ਰ ਵਿੱਚ ਮਾਈਕ ਦੀ ਇਜਾਜ਼ਤ ਦਿਓ।`, // TODO verify
    transcriptPlaceholder: "ਮਾਈਕ ਦਬਾਓ ਅਤੇ ਬੋਲੋ। ਜੋ ਤੁਸੀਂ ਬੋਲੋਗੇ, ਇੱਥੇ ਲਿਖਿਆ ਦਿਖੇਗਾ।", // TODO verify
    understanding: "ਸਮਝ ਰਹੇ ਹਾਂ…", // TODO verify
    chipsHeading: "ਡਾਕਟਰ ਲਈ ਲਿਖਿਆ ਗਿਆ", // TODO verify
    micStopAria: "ਮਾਈਕ ਬੰਦ ਕਰੋ", // TODO verify
    micStartAria: "ਮਾਈਕ ਚਾਲੂ ਕਰੋ", // TODO verify
    listeningLine: "ਸੁਣ ਰਹੇ ਹਾਂ… ਬੋਲਦੇ ਰਹੋ", // TODO verify
    tapToSpeak: "ਬੋਲਣ ਲਈ ਮਾਈਕ ਦਬਾਓ", // TODO verify
    typedPlaceholder: "ਆਪਣੀ ਤਕਲੀਫ਼ ਇੱਥੇ ਲਿਖੋ…", // TODO verify
    typedAria: "ਤਕਲੀਫ਼ ਲਿਖੋ", // TODO verify
    sendAria: "ਭੇਜੋ", // TODO verify
    replay: "ਫਿਰ ਸੁਣੋ", // TODO verify
    typeToggleAria: "ਲਿਖ ਕੇ ਦੱਸੋ", // TODO verify
    sendToDoctor: "ਡਾਕਟਰ ਨੂੰ ਭੇਜੋ", // TODO verify
    sendHint: "ਕੁਝ ਬੋਲਣ ਤੋਂ ਬਾਅਦ ਇਹ ਬਟਨ ਚਾਲੂ ਹੋਵੇਗਾ। ਤੁਹਾਡੀ ਗੱਲ ਇਹ ਬਟਨ ਦਬਾਉਣ 'ਤੇ ਹੀ ਡਾਕਟਰ ਤੱਕ ਜਾਵੇਗੀ।", // TODO verify
    notSentYet: "ਹਾਲੇ ਡਾਕਟਰ ਨੂੰ ਨਹੀਂ ਗਿਆ। ਭੇਜਣ ਲਈ ਹਰਾ ਬਟਨ ਦਬਾਓ।", // TODO verify
  },
  waiting: {
    reading: "ਡਾਕਟਰ ਸਾਹਿਬ ਤੁਹਾਡੀ ਗੱਲ ਪੜ੍ਹ ਰਹੇ ਹਨ", // TODO verify
    ahead: (n: number): string => `ਤੁਹਾਡੇ ਤੋਂ ਪਹਿਲਾਂ ${n} ਮਰੀਜ਼ ਹਨ`, // TODO verify
    next: "ਅਗਲਾ ਨੰਬਰ ਤੁਹਾਡਾ ਹੈ", // TODO verify
    body: "ਡਾਕਟਰ ਸਾਹਿਬ ਕੁਝ ਪੁੱਛਣਗੇ ਤਾਂ ਇੱਥੇ ਹੀ ਦਿਖੇਗਾ ਅਤੇ ਬੋਲ ਕੇ ਸੁਣਾਇਆ ਜਾਵੇਗਾ। ਸਕਰੀਨ ਦੇ ਕੋਲ ਰਹੋ।", // TODO verify
    yourNumber: "ਤੁਹਾਡਾ ਨੰਬਰ", // TODO verify
    toldDoctor: "ਤੁਸੀਂ ਡਾਕਟਰ ਨੂੰ ਦੱਸਿਆ", // TODO verify
    addMorePrompt: "ਹੋਰ ਜੋ ਦੱਸਣਾ ਹੈ, ਬੋਲੋ", // TODO verify
    addMore: "ਕੁਝ ਹੋਰ ਦੱਸਣਾ ਹੈ?", // TODO verify
  },
  question: {
    asking: "ਡਾਕਟਰ ਸਾਹਿਬ ਪੁੱਛ ਰਹੇ ਹਨ।", // TODO verify
    header: (doctor: string): string => `${doctor} ਪੁੱਛ ਰਹੇ ਹਨ`, // TODO verify
    defaultDoctor: "ਡਾਕਟਰ ਸਾਹਿਬ", // TODO verify
    hearAgain: "ਫਿਰ ਸੁਣੋ", // TODO verify
    sentThanks: "ਧੰਨਵਾਦ। ਤੁਹਾਡਾ ਜਵਾਬ ਡਾਕਟਰ ਸਾਹਿਬ ਨੂੰ ਭੇਜ ਦਿੱਤਾ।", // TODO verify
    sendError: "ਜਵਾਬ ਨਹੀਂ ਭੇਜ ਸਕੇ। ਫਿਰ ਕੋਸ਼ਿਸ਼ ਕਰੋ।", // TODO verify
    sending: "ਭੇਜ ਰਹੇ ਹਾਂ…", // TODO verify
    answerLabel: "ਮਾਈਕ ਦਬਾ ਕੇ ਜਵਾਬ ਬੋਲੋ", // TODO verify
    chooseAnswer: "ਜਵਾਬ ਚੁਣੋ", // TODO verify
    orSpeak: "ਜਾਂ ਮਾਈਕ ਦਬਾ ਕੇ ਜਵਾਬ ਬੋਲੋ", // TODO verify
    yourAnswer: "ਤੁਹਾਡਾ ਜਵਾਬ", // TODO verify
    clear: "ਮਿਟਾਓ", // TODO verify
    pressSend: "ਜਵਾਬ ਭੇਜਣ ਲਈ ਹਰਾ ਬਟਨ ਦਬਾਓ।", // TODO verify
  },
  done: {
    thanks: (name: string): string =>
      `ਧੰਨਵਾਦ ${name} ਜੀ! ਡਾਕਟਰ ਸਾਹਿਬ ਨੇ ਤੁਹਾਡੀ ਦਵਾਈ ਲਿਖ ਦਿੱਤੀ ਹੈ। ਦਵਾਈਆਂ ਸਕਰੀਨ ਉੱਤੇ ਲਿਖੀਆਂ ਹਨ।`, // TODO verify
    pointDownload: "ਦਵਾਈ ਦੀ ਪਰਚੀ ਡਾਊਨਲੋਡ ਕਰਨ ਲਈ ਇਹ ਹਰਾ ਬਟਨ ਦਬਾਓ।", // TODO verify
    heading: (name: string): string => `ਧੰਨਵਾਦ, ${name} ਜੀ`, // TODO verify
    wrote: "ਡਾਕਟਰ ਸਾਹਿਬ ਨੇ ਤੁਹਾਡੀ ਦਵਾਈ ਲਿਖ ਦਿੱਤੀ ਹੈ।", // TODO verify
    yourMedicines: "ਤੁਹਾਡੀਆਂ ਦਵਾਈਆਂ", // TODO verify
    hearAll: "ਸਾਰੀ ਦਵਾਈ ਸੁਣੋ", // TODO verify
    listenTo: (medicine: string): string => `${medicine} ਸੁਣੋ`, // TODO verify
    slots: { morning: "ਸਵੇਰ", afternoon: "ਦੁਪਹਿਰ", night: "ਰਾਤ" }, // TODO verify
    yes: "ਹਾਂ", // TODO verify
    no: "ਨਹੀਂ", // TODO verify
    adviceTitle: "ਡਾਕਟਰ ਸਾਹਿਬ ਦੀ ਸਲਾਹ", // TODO verify
    download: "ਦਵਾਈ ਦੀ ਪਰਚੀ ਡਾਊਨਲੋਡ ਕਰੋ (PDF)", // TODO verify
    showChemist: "ਇਹ ਪਰਚੀ ਕੈਮਿਸਟ ਅਤੇ ਘਰਦਿਆਂ ਨੂੰ ਦਿਖਾ ਸਕਦੇ ਹੋ।", // TODO verify
    askDownload: "ਕੀ ਤੁਸੀਂ ਦਵਾਈ ਦੀ ਪਰਚੀ ਡਾਊਨਲੋਡ ਕਰਨਾ ਚਾਹੁੰਦੇ ਹੋ?", // TODO verify
    yesNoLabel: "ਹਾਂ ਜਾਂ ਨਹੀਂ ਬੋਲੋ", // TODO verify
    downloadStarted: "ਠੀਕ ਹੈ। ਪਰਚੀ ਡਾਊਨਲੋਡ ਹੋ ਰਹੀ ਹੈ।", // TODO verify
    downloadSkipped: "ਠੀਕ ਹੈ। ਜਦੋਂ ਚਾਹੋ, ਹੇਠਾਂ ਹਰਾ ਬਟਨ ਦਬਾਓ।", // TODO verify
    askAgain: "ਸਮਝ ਨਹੀਂ ਆਇਆ। ਹਾਂ ਜਾਂ ਨਹੀਂ ਬੋਲੋ।", // TODO verify
    downloadError: "ਪਰਚੀ ਡਾਊਨਲੋਡ ਨਹੀਂ ਹੋ ਸਕੀ। ਫਿਰ ਹਰਾ ਬਟਨ ਦਬਾਓ।", // TODO verify
    goHome: "ਹੋਮ ਪੇਜ ਤੇ ਜਾਓ", // TODO verify
    newPatient: "ਨਵਾਂ ਮਰੀਜ਼ ਸ਼ੁਰੂ ਕਰੋ", // TODO verify
    closedThanks: (name: string): string => `ਧੰਨਵਾਦ ${name} ਜੀ। ਡਾਕਟਰ ਸਾਹਿਬ ਨੇ ਤੁਹਾਡੀ ਗੱਲ ਦੇਖ ਲਈ ਹੈ।`, // TODO verify
    closedBody: "ਡਾਕਟਰ ਸਾਹਿਬ ਨੇ ਤੁਹਾਡੀ ਗੱਲ ਦੇਖ ਲਈ ਹੈ।", // TODO verify
  },
  voiceAnswer: {
    defaultLabel: "ਬੋਲ ਕੇ ਜਵਾਬ ਦਿਓ", // TODO verify
    stop: "ਰੁਕੋ", // TODO verify
    listening: "ਸੁਣ ਰਹੇ ਹਾਂ… ਬੋਲੋ", // TODO verify
    typedPlaceholder: "ਇੱਥੇ ਲਿਖੋ…", // TODO verify
    typedAria: "ਲਿਖ ਕੇ ਜਵਾਬ", // TODO verify
    send: "ਭੇਜੋ", // TODO verify
    typeInstead: "ਲਿਖ ਕੇ ਦੱਸਣਾ ਹੈ?", // TODO verify
  },
  medicineNotice: "ਦਵਾਈ ਡਾਕਟਰ ਸਾਹਿਬ ਹੀ ਦੱਸਣਗੇ। ਤੁਸੀਂ ਆਪਣੀ ਤਕਲੀਫ਼ ਦੱਸਦੇ ਰਹੋ।", // TODO verify
};
