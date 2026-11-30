// Patient-facing strings in Marathi (Devanagari).
// TODO verify: every string below was written without a native reader and must be
// checked by a Marathi speaker before real patients use it.
import type { Strings } from "./hi";

export const mr: Strings = {
  app: {
    tapToHear: "आवाज ऐकण्यासाठी येथे दाबा", // TODO verify
    number: "क्रमांक", // TODO verify
    newPatient: "नवीन रुग्ण", // TODO verify
    newPatientConfirm: "हो, नवीन रुग्ण", // TODO verify
    doctorReading: "डॉक्टर तुमची माहिती वाचत आहेत. कृपया थोडे थांबा.", // TODO verify
    stepsLabel: "तुमच्या भेटीचे टप्पे", // TODO verify
    steps: ["नाव", "त्रास", "डॉक्टर", "औषध"], // TODO verify
    voiceOff: "Voice needs a Sarvam key. You can type instead.",
  },
  signup: {
    intro: "नमस्कार! तुमचे नाव आणि वय सांगा. मग तुमचा त्रास बोलून सांगा.", // TODO verify
    title: "नमस्कार", // TODO verify
    subtitle: "तुमचे नाव आणि वय सांगा. मग तुमचा त्रास बोलून सांगा.", // TODO verify
    listen: "ऐका", // TODO verify
    nameLabel: "तुमचे नाव", // TODO verify
    namePlaceholder: "उदा. कमला देवी", // TODO verify
    nameError: "तुमचे नाव लिहा किंवा बोला.", // TODO verify
    ageError: "वय लिहा (0 ते 120 वर्षे).", // TODO verify
    dictationStop: "थांबा", // TODO verify
    dictationStart: "नाव बोलून लिहा", // TODO verify
    ageLabel: "वय (वर्षे)", // TODO verify
    ageDown: "वय एक कमी", // TODO verify
    ageUp: "वय एक जास्त", // TODO verify
    sexLegend: "तुम्ही आहात", // TODO verify
    optional: "(हवे असल्यास)", // TODO verify
    sexes: { F: "महिला", M: "पुरुष", O: "इतर" }, // TODO verify
    serverError: "सर्व्हरशी जोडता आले नाही. इंटरनेट तपासून पुन्हा दाबा.", // TODO verify
    next: "पुढे जा", // TODO verify
    privacy: "तुमची माहिती फक्त डॉक्टरांसाठी आहे.", // TODO verify
    cleanName: (spoken: string): string =>
      spoken
        .replace(/[।.,]/g, "")
        .replace(/^(माझे नाव|नाव)\s*/, "")
        .replace(/\s*(आहे)$/, "")
        .trim(), // TODO verify
  },
  record: {
    greeting: (name: string, token: number): string =>
      `नमस्कार ${name}. तुमचा क्रमांक ${token} आहे. माइक दाबा आणि तुमचा त्रास सांगा.`, // TODO verify
    title: (name: string): string => `${name}, तुमचा त्रास सांगा`, // TODO verify
    subtitle: "घरी जसे बोलता तसेच बोला.", // TODO verify
    sent: "तुमची माहिती डॉक्टरांपर्यंत पोहोचली आहे. स्क्रीनजवळ थांबा, डॉक्टर काही विचारू शकतात.", // TODO verify
    sendError: "पाठवता आले नाही. इंटरनेट तपासून पुन्हा दाबा.", // TODO verify
    serverError: "सर्व्हरशी संपर्क होत नाही. पुन्हा बोला.", // TODO verify
    micError: (code: string): string =>
      `माइक चालला नाही (${code}). खाली लिहून सांगा, किंवा ब्राउझरमध्ये माइकची परवानगी द्या.`, // TODO verify
    transcriptPlaceholder: "माइक दाबा आणि बोला. तुम्ही जे बोलाल ते येथे लिहिलेले दिसेल.", // TODO verify
    understanding: "समजून घेत आहोत…", // TODO verify
    chipsHeading: "डॉक्टरांसाठी लिहिले", // TODO verify
    micStopAria: "माइक बंद करा", // TODO verify
    micStartAria: "माइक सुरू करा", // TODO verify
    listeningLine: "ऐकत आहोत… बोलत राहा", // TODO verify
    tapToSpeak: "बोलण्यासाठी माइक दाबा", // TODO verify
    typedPlaceholder: "तुमचा त्रास येथे लिहा…", // TODO verify
    typedAria: "त्रास लिहा", // TODO verify
    sendAria: "पाठवा", // TODO verify
    replay: "पुन्हा ऐका", // TODO verify
    typeToggleAria: "लिहून सांगा", // TODO verify
    sendToDoctor: "डॉक्टरांना पाठवा", // TODO verify
    sendHint: "काही बोलल्यानंतर हे बटण चालू होईल. हे बटण दाबल्यावरच तुमचे बोलणे डॉक्टरांपर्यंत जाईल.", // TODO verify
    notSentYet: "अजून डॉक्टरांना पाठवलेले नाही. पाठवण्यासाठी हिरवे बटण दाबा.", // TODO verify
  },
  waiting: {
    reading: "डॉक्टर तुमची माहिती वाचत आहेत", // TODO verify
    ahead: (n: number): string => `तुमच्या आधी ${n} रुग्ण आहेत`, // TODO verify
    next: "पुढचा क्रमांक तुमचा आहे", // TODO verify
    body: "डॉक्टरांनी काही विचारले तर ते येथेच दिसेल आणि बोलून ऐकवले जाईल. स्क्रीनजवळ थांबा.", // TODO verify
    yourNumber: "तुमचा क्रमांक", // TODO verify
    toldDoctor: "तुम्ही डॉक्टरांना सांगितले", // TODO verify
    addMorePrompt: "आणखी काही सांगायचे असेल तर बोला", // TODO verify
    addMore: "आणखी काही सांगायचे आहे का?", // TODO verify
  },
  question: {
    asking: "डॉक्टर विचारत आहेत.", // TODO verify
    header: (doctor: string): string => `${doctor} विचारत आहेत`, // TODO verify
    defaultDoctor: "डॉक्टर", // TODO verify
    hearAgain: "पुन्हा ऐका", // TODO verify
    sentThanks: "धन्यवाद. तुमचे उत्तर डॉक्टरांना पाठवले.", // TODO verify
    sendError: "उत्तर पाठवता आले नाही. पुन्हा प्रयत्न करा.", // TODO verify
    sending: "पाठवत आहोत…", // TODO verify
    answerLabel: "माइक दाबून उत्तर बोला", // TODO verify
    chooseAnswer: "उत्तर निवडा", // TODO verify
    orSpeak: "किंवा माइक दाबून उत्तर बोला", // TODO verify
    yourAnswer: "तुमचे उत्तर", // TODO verify
    clear: "पुसा", // TODO verify
    pressSend: "उत्तर पाठवण्यासाठी हिरवे बटण दाबा.", // TODO verify
  },
  done: {
    thanks: (name: string): string =>
      `धन्यवाद ${name}! डॉक्टरांनी तुमचे औषध लिहिले आहे. औषधे स्क्रीनवर लिहिली आहेत.`, // TODO verify
    pointDownload: "औषधांची चिठ्ठी डाउनलोड करण्यासाठी हे हिरवे बटण दाबा.", // TODO verify
    heading: (name: string): string => `धन्यवाद, ${name}`, // TODO verify
    wrote: "डॉक्टरांनी तुमचे औषध लिहिले आहे.", // TODO verify
    yourMedicines: "तुमची औषधे", // TODO verify
    hearAll: "सर्व औषधे ऐका", // TODO verify
    listenTo: (medicine: string): string => `${medicine} ऐका`, // TODO verify
    slots: { morning: "सकाळ", afternoon: "दुपार", night: "रात्र" }, // TODO verify
    yes: "हो", // TODO verify
    no: "नाही", // TODO verify
    adviceTitle: "डॉक्टरांचा सल्ला", // TODO verify
    download: "औषधांची चिठ्ठी डाउनलोड करा (PDF)", // TODO verify
    showChemist: "ही चिठ्ठी केमिस्ट आणि घरच्यांना दाखवू शकता.", // TODO verify
    askDownload: "तुम्हाला औषधांची चिठ्ठी डाउनलोड करायची आहे का?", // TODO verify
    yesNoLabel: "होय किंवा नाही म्हणा", // TODO verify
    downloadStarted: "ठीक आहे. चिठ्ठी डाउनलोड होत आहे.", // TODO verify
    downloadSkipped: "ठीक आहे. हवे तेव्हा खालचे हिरवे बटण दाबा.", // TODO verify
    askAgain: "समजले नाही. होय किंवा नाही म्हणा.", // TODO verify
    downloadError: "चिठ्ठी डाउनलोड होऊ शकली नाही. पुन्हा हिरवे बटण दाबा.", // TODO verify
    goHome: "मुख्य पानावर जा", // TODO verify
    newPatient: "नवीन रुग्ण सुरू करा", // TODO verify
    closedThanks: (name: string): string => `धन्यवाद ${name}. डॉक्टरांनी तुमची माहिती पाहिली आहे.`, // TODO verify
    closedBody: "डॉक्टरांनी तुमची माहिती पाहिली आहे.", // TODO verify
  },
  voiceAnswer: {
    defaultLabel: "बोलून उत्तर द्या", // TODO verify
    stop: "थांबा", // TODO verify
    listening: "ऐकत आहोत… बोला", // TODO verify
    typedPlaceholder: "येथे लिहा…", // TODO verify
    typedAria: "लिहून उत्तर", // TODO verify
    send: "पाठवा", // TODO verify
    typeInstead: "लिहून सांगायचे आहे का?", // TODO verify
  },
  medicineNotice: "औषध डॉक्टरच सांगतील. तुम्ही तुमचा त्रास सांगत राहा.", // TODO verify
};
