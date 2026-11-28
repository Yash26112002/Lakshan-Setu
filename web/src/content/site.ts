// Everything on the homepage that you will want to edit lives here.
// Change the text, save, and the page updates.
//
// Language codes: "hi" = Hindi, "hr" = Haryanvi, "pa" = Punjabi. They are OUR codes.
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
  /** One line under the hero headline. */
  tagline: string;
  /** "The doctor decides. The app listens and explains." in this language (blue band). */
  principleLine: string;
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
  },
  {
    code: "hr", htmlLang: "hi", name: "Haryanvi", native: "हरियाणवी", status: "live",
    tagline: "थारी बोली, डागदर की समझ।",
    principleLine: "फैसला डागदर का। सुणना अर समझाणा म्हारा काम।",
  },
  {
    code: "pa", htmlLang: "pa", name: "Punjabi", native: "ਪੰਜਾਬੀ", status: "live",
    tagline: "ਤੁਹਾਡੀ ਬੋਲੀ, ਡਾਕਟਰ ਦੀ ਸਮਝ।",
    principleLine: "ਫ਼ੈਸਲਾ ਡਾਕਟਰ ਦਾ। ਸੁਣਨਾ ਤੇ ਸਮਝਾਉਣਾ ਸਾਡਾ।",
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
  /** Shown in the footer and the team section. */
  builtFor: "Built for the Wispr × Scaler hackathon, 2026",

  /** After uploading the demo to YouTube, paste the video id here
   *  (the part after "v=" in https://www.youtube.com/watch?v=XXXXXXXXXXX). */
  demoYoutubeId: "",

  /** Public GitHub repo, shown in the footer. Leave empty to hide. */
  repoUrl: "",

  founders: [
    {
      name: "Yash Sangwan",
      role: "Co-founder, voice pipeline and word matching",
      // Fill in your own background. Template:
      // "[Course / job, college / company]. [One thing you built before]. [One line on why
      //  patients' words getting lost in a short consult matters to you.]"
      bio: "Replace this with your background: where you study or work, and what you built before. Add one line on why patients' words getting lost matters to you.",
      photo: "/founders/yash.jpg",
      linkedin: "",
      github: "",
    },
    {
      name: "Founder Two",
      role: "Co-founder, product and doctor experience",
      bio: "Replace this with your teammate's background and what they owned in Lakshan Setu: the doctor screens, the prescription flow, the demo.",
      photo: "/founders/founder-2.jpg",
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
      doctor: "Headache. Denies: stomach burning",
      verified: false,
    },
    {
      said: "गोड्डे दुखै सैं अर कमर टूट री सै",
      match: "गोड्डे दुखै",
      language: "hr",
      doctor: "Joint pain, back pain",
      verified: false,
    },
    {
      said: "ਪਿਸ਼ਾਬ ਕਰਦੇ ਸਮੇਂ ਜਲਣ ਹੁੰਦੀ ਹੈ",
      match: "ਪਿਸ਼ਾਬ ਕਰਦੇ ਸਮੇਂ ਜਲਣ",
      language: "pa",
      doctor: "Burning urination",
      verified: false,
    },
  ];

/** The languages section: the same complaint said in each language. A language with no phrase on
 *  a row simply gets no tile on that row. */
export const languageCompare: Array<{
  meaning: string;
  phrases: Partial<Record<LangCode, string>>;
  doctor: string;
}> = [
    {
      meaning: "My head has hurt for three days",
      phrases: {
        hi: "तीन दिन से सिर में दर्द है",
        hr: "तीन दिन तै सिर में दर्द सै",
        pa: "ਤਿੰਨ ਦਿਨਾਂ ਤੋਂ ਸਿਰ ਵਿੱਚ ਦਰਦ ਹੈ",
      },
      doctor: "Headache, 3 days",
    },
    {
      meaning: "I feel dizzy",
      phrases: {
        hi: "मुझे चक्कर आते हैं",
        hr: "म्हारै चक्कर आवै सै",
        pa: "ਮੈਨੂੰ ਚੱਕਰ ਆਉਂਦੇ ਹਨ",
      },
      doctor: "Dizziness (chakkar)",
    },
    {
      meaning: "I do not have fever",
      phrases: {
        hi: "मुझे बुखार नहीं है",
        hr: "म्हारै बुखार कोनी सै",
        pa: "ਮੈਨੂੰ ਬੁਖ਼ਾਰ ਨਹੀਂ ਹੈ",
      },
      doctor: "Denies: fever",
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
      who: "A 54-year-old farmer",
      place: "Village dispensary, Haryana",
      language: "hr",
      said: "सीने में गैस का दर्द से, पसीना भी आवे",
      happened:
        "Both symptoms are written down for the doctor. The app does not judge how serious they are; the doctor does.",
      doctorSaw: "Chest pain, sweating",
      photo: "/stories/dispensary-haryana.jpg",
      alt: "A doctor checks an older man's blood pressure while the man rests a hand on his chest",
    },
    {
      who: "A 62-year-old grandmother",
      place: "Community health centre, Punjab",
      language: "pa",
      said: "ਦਵਾਈ ਕਦੋਂ ਖਾਣੀ ਹੈ?",
      happened:
        "She hears each medicine read aloud in Punjabi and takes home a slip with morning, afternoon and night marked.",
      doctorSaw: "Prescription explained and downloaded",
      photo: "/stories/chc-punjab.jpg",
      alt: "An elderly woman holds a medicine slip while a young man shows her something on his phone",
    },
    {
      who: "A 45-year-old mother of three",
      place: "Community health centre, Rajasthan",
      language: "hi",
      said: "कोई दवाई बता दो",
      happened: "The app gently says the doctor will decide, and tells the doctor she asked.",
      doctorSaw: "Asked for medicine during intake",
      photo: "/stories/chc-rajasthan.jpg",
      alt: "An elderly woman looks at a phone while a young doctor waits at his desk",
    },
  ];

/** Two optional photos. An empty `src` hides the picture and the layout stays balanced.
 *  To use one: save it in web/public/scenes/ and set src to "/scenes/kiosk-waiting-room.jpg"
 *  or "/scenes/village-reach.jpg". */
export const sectionPhotos = {
  kiosk: { src: "", alt: "A village woman speaks to a kiosk in a clinic waiting room" },
  reach: { src: "", alt: "A health worker holds a phone while a village woman describes her problem" },
};
