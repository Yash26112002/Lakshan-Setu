// Everything on the homepage that you will want to edit lives here.
// Change the text, save, and the page updates.
//
// Language codes: "hi" = Hindi, "hr" = Haryanvi, "pa" = Punjabi, "mr" = Marathi. They are OUR codes.
// For the HTML `lang` attribute always use the language's `htmlLang` (see `languages` below):
// lang="hr" would mean Croatian, not Haryanvi.
// Every Haryanvi and Punjabi line below was written by an AI and has NOT been
// checked by a native speaker. Check each one before the demo video.

export interface Founder {
  name: string;
  role: string;
  /** Two or three sentences: background, and why this problem matters to you. */
  bio: string;
  /** Path under web/public, e.g. "/founders/founder-1.jpg". Initials show if missing. */
  photo: string;
  linkedin?: string;
  github?: string;
}

export interface LanguageEntry {
  /** Our internal code (also the patient's language code in the app). */
  code: string;
  /** Value for the HTML lang attribute. Haryanvi has no code of its own, so it uses "hi". */
  htmlLang: string;
  /** English name, shown in chips and on the doctor side. */
  name: string;
  /** The language's name in its own script. */
  native: string;
  /** Only "live" languages are shown on the homepage. */
  status: "live" | "soon";
  /** Optional. No longer shown on the homepage (the page never repeats one line per language),
   *  so a new language does not need it. */
  tagline?: string;
  /** Optional, same as `tagline`. */
  principleLine?: string;
  /** "Choose your language" in this language: the rotating heading on the kiosk's language screen.
   *  Empty means skip it (Haryanvi patients read the Hindi line). Written by AI. A native speaker must check these lines. */
  chooseLine?: string;
  /** "Talk in <language>": the line under the name on that language's tile. Written by AI. A native speaker must check these lines. */
  pickLine?: string;
}

/** The ONE list of patient languages. Every language-specific line on the homepage is read from
 *  here, never typed in JSX. Add a language here and it appears everywhere.
 *
 *  Set `status: "live"` ONLY after the backend, the lexicon pack and the Sarvam language mapping
 *  for that language really work. Use "soon" to keep an entry here without showing it.
 *  All lines below were written by an AI and are not checked by a native speaker. */
export const languages = [
  {
    code: "hi", htmlLang: "hi", name: "Hindi", native: "हिन्दी", status: "live",
    tagline: "आपकी बोली, डॉक्टर की समझ।",
    principleLine: "फ़ैसला डॉक्टर का। ऐप सिर्फ़ सुनता और समझाता है।",
    chooseLine: "अपनी भाषा चुनिए",
    pickLine: "हिन्दी में बात करें",
  },
  {
    code: "hr", htmlLang: "hi", name: "Haryanvi", native: "हरियाणवी", status: "live",
    tagline: "थारी बोली, डागदर की समझ।",
    principleLine: "फैसला डागदर का। सुणना अर समझाणा म्हारा काम।",
    chooseLine: "",
    pickLine: "हरियाणवी में बात करो",
  },
  {
    code: "pa", htmlLang: "pa", name: "Punjabi", native: "ਪੰਜਾਬੀ", status: "live",
    tagline: "ਤੁਹਾਡੀ ਬੋਲੀ, ਡਾਕਟਰ ਦੀ ਸਮਝ।",
    principleLine: "ਫ਼ੈਸਲਾ ਡਾਕਟਰ ਦਾ। ਸੁਣਨਾ ਤੇ ਸਮਝਾਉਣਾ ਸਾਡਾ।",
    chooseLine: "ਆਪਣੀ ਭਾਸ਼ਾ ਚੁਣੋ",
    pickLine: "ਪੰਜਾਬੀ ਵਿੱਚ ਗੱਲ ਕਰੋ",
  },
  {
    code: "mr", htmlLang: "mr", name: "Marathi", native: "मराठी", status: "live",
    tagline: "तुमची बोली, डॉक्टरांची समज.",
    principleLine: "निर्णय डॉक्टरांचा. ॲप फक्त ऐकते आणि समजावते.",
    chooseLine: "तुमची भाषा निवडा",
    pickLine: "मराठीत बोला",
  },
] as const satisfies readonly LanguageEntry[];

export type LangCode = (typeof languages)[number]["code"];
export type Lang = LangCode;
export const liveLanguages = languages.filter((l) => l.status === "live");

const byCode = (code: string): LanguageEntry | undefined => (languages as readonly LanguageEntry[]).find((l) => l.code === code);
/** HTML lang attribute for one of our language codes (never "hr", which is Croatian). */
export const htmlLangOf = (code: string): string => byCode(code)?.htmlLang ?? "en";
export const languageName = (code: string): string => byCode(code)?.name ?? code;
/** "Hindi, Haryanvi and Punjabi" built from the live languages. */
export const liveLanguageList = (): string => {
  const names = liveLanguages.map((l) => l.name);
  return names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
};

export const site = {
  /** Optional line under the team heading. Hidden when empty. */
  teamLine: "",

  /** Footer line explaining the name. */
  meaning: "लक्षण सेतु means a bridge for symptoms.",

  /** After uploading the demo to YouTube, paste the video id here
   *  (the part after "v=" in https://www.youtube.com/watch?v=XXXXXXXXXXX). */
  demoYoutubeId: "MWs1Xy77FyY",

  /** Public GitHub repo, shown in the footer. Leave empty to hide. */
  repoUrl: "",

  founders: [
    {
      name: "Yash Sangwan",
      role: "Application developer",
      bio: "",
      photo: "/founders/yash-sangwan.jpg",
      linkedin: "",
      github: "",
    },
    {
      name: "Pradyumn Bagry",
      role: "Application developer",
      bio: "",
      photo: "/founders/pradyumn-bagry.jpg",
      linkedin: "",
      github: "",
    },
  ] satisfies Founder[],
};


/** Hero card. `match` must be an exact piece of `said`; it is what gets highlighted.
 *  `doctor` is what the doctor's screen shows. Order alternates the languages. */
export const heroExamples: Array<{
  said: string;
  match: string;
  language: LangCode;
  doctor: string;
  verified: boolean;
}> = [
    {
      said: "तीन दिन से सिर में बहुत दर्द है",
      match: "सिर में बहुत दर्द",
      language: "hi",
      doctor: "Headache, 3 days, severe",
      verified: false,
    },
    {
      said: "दो हफ़्ते से जी उचटता है",
      match: "जी उचटता",
      language: "hr",
      doctor: "Jee uchatna (unease, off food), 2 weeks. May mean: loss of appetite, nausea, low mood",
      verified: false,
    },
    {
      said: "ਮੇਰੇ ਸਿਰ ਵਿੱਚ ਤਿੰਨ ਦਿਨਾਂ ਤੋਂ ਬਹੁਤ ਦਰਦ ਹੈ",
      match: "ਸਿਰ ਵਿੱਚ ਤਿੰਨ ਦਿਨਾਂ ਤੋਂ ਬਹੁਤ ਦਰਦ",
      language: "pa",
      doctor: "Headache, 3 days, severe",
      verified: false,
    },
    {
      said: "पेट में जलन नहीं है लेकिन सिर में दर्द है",
      match: "सिर में दर्द",
      language: "hi",
      doctor: "Headache. Denies: burning in the stomach",
      verified: false,
    },
    {
      said: "गोड्डे दुखै सैं अर कमर टूट री सै",
      match: "गोड्डे दुखै",
      language: "hr",
      doctor: "Joint or knee pain, back pain",
      verified: false,
    },
    {
      said: "ਪਿਸ਼ਾਬ ਕਰਦੇ ਸਮੇਂ ਜਲਣ ਹੁੰਦੀ ਹੈ",
      match: "ਪਿਸ਼ਾਬ ਕਰਦੇ ਸਮੇਂ ਜਲਣ",
      language: "pa",
      doctor: "Burning while passing urine",
      verified: false,
    },
    {
      said: "मला तीन दिवसांपासून डोके खूप दुखत आहे",
      match: "डोके खूप दुखत",
      language: "mr",
      doctor: "Headache, 3 days, severe",
      verified: false,
    },
  ];

/** The three problem cards. All homepage phrases live in this file. */
export const problems: Array<{
  language: LangCode;
  said: string;
  icon: "phrase" | "words" | "medicine";
  title: string;
  body: string;
}> = [
  {
    language: "hi",
    said: "जी घबरा रहा है",
    icon: "phrase",
    title: "One phrase, several meanings",
    body: "It can mean palpitations, restlessness or nausea. The app keeps the patient's exact words and shows the doctor what else the phrase may mean.",
  },
  {
    language: "hr",
    said: "गोड्डे दुखै सैं",
    icon: "words",
    title: "Everyday words, not textbook ones",
    body: "Patients say godde for their knees. The app knows the local word, gives the doctor \"Joint or knee pain\", and keeps the patient's word beside it.",
  },
  {
    language: "mr",
    said: "गोळी कधी घ्यायची?",
    icon: "medicine",
    title: "Medicines leave unexplained",
    body: "The prescription is written in English. The app reads every medicine aloud in the patient's language and gives a slip with morning, afternoon and night marked.",
  },
];

/** The Languages section's one example card: one complaint, shown in one language at a time.
 *  Every `doctor` line is the real output of the matcher for these phrases
 *  (check with server/scripts/check_homepage_examples.py). A language with no phrase on an example
 *  simply gets no tab for it. */
export const languageCompare: Array<{
  id: string;
  /** Short English name for the example picker. */
  label: string;
  phrases: Partial<Record<LangCode, string>>;
  /** One line per finding, as the doctor's screen shows it. */
  doctor: string[];
  /** Optional "May mean" line under the findings. */
  mayMean?: string;
}> = [
  {
    id: "fever",
    label: "Fever and body ache",
    phrases: {
      hi: "दो दिन से तेज़ बुखार और बदन में दर्द है",
      hr: "दो दिन तै तेज़ बुखार सै अर बदन में दर्द सै",
      pa: "ਦੋ ਦਿਨਾਂ ਤੋਂ ਤੇਜ਼ ਬੁਖ਼ਾਰ ਤੇ ਸਰੀਰ ਵਿੱਚ ਦਰਦ ਹੈ",
      mr: "दोन दिवसांपासून खूप ताप आणि अंग दुखत आहे",
    },
    doctor: ["Fever, 2 days, severe", "Body aches, 2 days, severe"],
  },
  {
    id: "headache",
    label: "Headache",
    phrases: {
      hi: "तीन दिन से सिर में दर्द है",
      hr: "तीन दिन तै सिर में दर्द सै",
      pa: "ਤਿੰਨ ਦਿਨਾਂ ਤੋਂ ਸਿਰ ਵਿੱਚ ਦਰਦ ਹੈ",
      mr: "तीन दिवसांपासून डोके दुखत आहे",
    },
    doctor: ["Headache, 3 days"],
  },
  {
    id: "dizzy",
    label: "Dizziness",
    phrases: {
      hi: "मुझे चक्कर आते हैं",
      hr: "म्हारै चक्कर आवै सै",
      pa: "ਮੈਨੂੰ ਚੱਕਰ ਆਉਂਦੇ ਹਨ",
      mr: "मला चक्कर येतात",
    },
    doctor: ["Dizziness (chakkar)"],
    mayMean: "May mean: vertigo, near-fainting (blackouts)",
  },
  {
    id: "nofever",
    label: "No fever",
    phrases: {
      hi: "मुझे बुखार नहीं है",
      hr: "म्हारै बुखार कोनी सै",
      pa: "ਮੈਨੂੰ ਬੁਖ਼ਾਰ ਨਹੀਂ ਹੈ",
      mr: "मला ताप नाही",
    },
    doctor: ["Denies: fever"],
  },
];

/** Illustrative cases for the stories strip: built from our phrase lists, not real patients.
 *  Save the photos in web/public/stories/ with exactly these file names (see HOMEPAGE_CONTENT.md).
 *  Set photo to "" to show a card with no picture. */
export const stories: Array<{
  who: string;
  place: string;
  language: LangCode;
  said: string;
  happened: string;
  doctorSaw: string;
  photo: string;
  /** What the picture shows, for screen readers. */
  alt: string;
  /** Label before `doctorSaw` (default "Doctor sees"). */
  footLabel?: string;
}> = [
    {
      who: "A 58-year-old woman",
      place: "Primary health centre, Haryana",
      language: "hr",
      said: "जी उचटता है",
      happened:
        "Her words are kept exactly as she said them. The doctor is told this phrase can mean poor appetite, nausea or low mood.",
      doctorSaw: "Jee uchatna (unease, off food). May mean: loss of appetite, nausea, low mood",
      photo: "/stories/phc-haryana.jpg",
      alt: "A village woman in an orange dupatta describes her problem while a doctor listens, with a tablet on the desk",
    },
    {
      who: "A 49-year-old man",
      place: "Civil hospital OPD, Punjab",
      language: "pa",
      said: "ਤਿੰਨ ਦਿਨਾਂ ਤੋਂ ਸਿਰ ਵਿੱਚ ਦਰਦ ਹੈ",
      happened:
        "He speaks in Punjabi. The doctor reads the symptom and how long it has lasted in English, with his own words beside it.",
      doctorSaw: "Headache, 3 days",
      photo: "/stories/civil-hospital-punjab.jpg",
      alt: "An older Sikh man holds his head while a doctor writes notes beside a tablet",
    },
    {
      who: "A 42-year-old woman",
      place: "District hospital OPD, Uttar Pradesh",
      language: "hi",
      said: "तीन दिन से बुखार है और पूरे बदन में दर्द है",
      happened: "Two symptoms in one breath. Both are listed for the doctor, each beside her own words.",
      doctorSaw: "Fever, body aches, 3 days",
      photo: "/stories/district-hospital-up.jpg",
      alt: "A woman holds her shoulder while a doctor with a phone in hand listens in a busy waiting room",
    },
    {
      who: "A 64-year-old farmer",
      place: "Village health sub-centre, Maharashtra",
      language: "mr",
      said: "दोन दिवसांपासून खोकला आणि ताप आहे",
      happened:
        "A health worker helped him use the kiosk. The doctor, in another village, read both symptoms with his own words beside them.",
      doctorSaw: "Cough, 2 days. Fever, 2 days",
      photo: "/stories/subcentre-maharashtra.jpg",
      alt: "An older man in a white cap rests a hand on his chest and points at a tablet while a woman in a saree listens, in a village health centre",
    },
    {
      who: "A 62-year-old grandmother",
      place: "Community health centre, Punjab",
      language: "pa",
      said: "ਦਵਾਈ ਕਦੋਂ ਖਾਣੀ ਹੈ?",
      happened:
        "She hears each medicine read aloud in Punjabi and takes home a slip with morning, afternoon and night marked.",
      footLabel: "She took home",
      doctorSaw: "A slip in Punjabi and English, with morning, afternoon and night marked",
      photo: "/stories/chc-punjab.jpg",
      alt: "An elderly woman holds a medicine slip while a young man shows her something on his phone",
    },
    {
      who: "A 45-year-old mother of three",
      place: "Community health centre, Rajasthan",
      language: "hi",
      said: "कोई दवाई बता दो",
      happened: "The app gently says the doctor will decide, and tells the doctor she asked.",
      doctorSaw: "Asked for medicine at the kiosk",
      photo: "/stories/chc-rajasthan.jpg",
      alt: "An elderly woman looks at a phone while a young doctor waits at his desk",
    },
  ];

/** Photos used by the homepage. An empty `src` hides the picture and the layout stays complete.
 *  Files live in web/public/scenes/. */
export const sectionPhotos = {
  kiosk: { src: "/scenes/consult.jpeg", alt: "A doctor listens to a patient across a clinic desk, with a tablet beside her notes" },
  reach: { src: "/scenes/village-reach.jpeg", alt: "An ASHA worker helps an elderly woman use a tablet at a village health centre" },
  demoPoster: { src: "/scenes/demo-poster.jpg", alt: "The patient kiosk and the doctor's screen side by side during a visit" },
};

/** Questions people ask. `{LIVE}` is replaced with the live language names when rendered. */
export const faq: Array<{ q: string; a: string }> = [
  {
    q: "Does Lakshan Setu diagnose or prescribe?",
    a: "No. It writes down what the patient says, gives the doctor a short English summary, and explains the doctor's prescription to the patient. Every medical decision is the doctor's.",
  },
  {
    q: "Which languages does it support?",
    a: "{LIVE}, today. Haryanvi is understood through our own Haryanvi phrase list on top of Hindi speech recognition. More regional languages are being added.",
  },
  {
    q: "What if a phrase can mean more than one thing?",
    a: "The doctor sees the patient's exact words, the most likely meaning, and what else it may mean, so they can ask before deciding.",
  },
  {
    q: "Does the patient need to read or type?",
    a: "No. Every prompt is read aloud, and the patient can speak instead of typing. Typing is there for anyone who prefers it.",
  },
  {
    q: "What happens to the patient's voice recording?",
    a: "It is sent to Sarvam AI, our speech provider, to be turned into text. Lakshan Setu does not save the recording. The text of the visit is saved so the doctor can read it.",
  },
  {
    q: "Is this a medical device?",
    a: "No. It is a communication aid for taking a history and explaining prescriptions. It does not replace a doctor's examination. In an emergency, call 108.",
  },
];
