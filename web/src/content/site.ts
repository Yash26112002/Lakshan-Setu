// Everything on the homepage that you will want to edit lives here.
// Change the text, save, and the page updates. No other file needs touching.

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
      role: "Co-founder, voice pipeline and lexicon",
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

/** Hero examples: real entries from data/lexicon. The highlighted part is what
 *  the lexicon matched; "doctor" is what the doctor's screen shows. */
export const heroExamples = [
  {
    said: "दो हफ़्ते से जी उचटता है",
    match: "जी उचटता",
    asked: "भूख नहीं लगती, उल्टी जैसा लगता है, या मन उदास रहता है?",
    answer: "भूख नहीं लगती",
    doctor: "Loss of appetite, 2 weeks",
    tone: "plain" as const,
  },
  {
    said: "सीने में गैस का दर्द से, पसीना भी आवे",
    match: "सीने में गैस का दर्द",
    asked: "",
    answer: "",
    doctor: "Chest pain with sweating. See immediately.",
    tone: "urgent" as const,
  },
  {
    said: "खड़ा होऊँ तो आखा के आगे अंधेरा छा जावे",
    match: "आखा के आगे अंधेरा छा जावे",
    asked: "",
    answer: "",
    doctor: "Near-fainting (blackouts) on standing",
    tone: "plain" as const,
  },
  {
    said: "तीन दिन से माथा भन्नावे से",
    match: "माथा भन्नावे",
    asked: "सिर में दर्द है, या चक्कर जैसा लगता है?",
    answer: "सिर में दर्द",
    doctor: "Headache, 3 days",
    tone: "plain" as const,
  },
];

/** Illustrative cases for the stories strip. Built from the phrase list; not real patients. */
export const stories = [
  {
    who: "A 58-year-old woman from Rohtak",
    said: "जी उचटता है",
    happened: "The app asks one question in her words. She taps “भूख नहीं लगती”.",
    doctorSaw: "Loss of appetite, 2 weeks",
    photo: "/stories/elderly-woman.jpg",
  },
  {
    who: "A 54-year-old farmer",
    said: "सीने में गैस का दर्द से, पसीना भी आवे",
    happened: "Chest pain with sweating raises a red flag. He moves to the top of the queue.",
    doctorSaw: "Chest pain with sweating. See immediately.",
    urgent: true,
    photo: "/stories/farmer.jpg",
  },
  {
    who: "A 67-year-old man",
    said: "खड़ा होऊँ तो आखा के आगे अंधेरा छा जावे",
    happened: "A phrase a translator would read as “darkness before the eyes” is mapped to a clinical term.",
    doctorSaw: "Near-fainting (blackouts)",
    photo: "/stories/elderly-man.jpg",
  },
  {
    who: "A 45-year-old mother of three",
    said: "कोई दवाई बता दो",
    happened: "The app gently says the doctor will decide, and tells the doctor she asked.",
    doctorSaw: "Asked for medicine during intake",
    photo: "/stories/mother.jpg",
  },
  {
    who: "A 34-year-old mason",
    said: "बदन टूट रया से, ताप भी आवे",
    happened: "Two symptoms in one breath, both kept with his exact words.",
    doctorSaw: "Body aches, fever",
    photo: "/stories/mason.jpg",
  },
  {
    who: "A 62-year-old grandmother",
    said: "दवाई कब खानी है?",
    happened: "She hears every medicine in Hindi and takes home a slip with morning, afternoon and night marked.",
    doctorSaw: "Prescription explained and downloaded",
    photo: "/stories/grandmother.jpg",
  },
];
