import { Demo } from "./home/Demo";
import { Faq } from "./home/Faq";
import { Footer } from "./home/Footer";
import { Hero } from "./home/Hero";
import { HowItWorks } from "./home/HowItWorks";
import { Languages } from "./home/Languages";
import { Nav } from "./home/Nav";
import { Principle } from "./home/Principle";
import { Problem } from "./home/Problem";
import { Stories } from "./home/Stories";
import { Team } from "./home/Team";

/** The story: problem, how it works, languages, proof, demo, questions. Tones alternate (see Section). */
export default function Home() {
  return (
    <div data-page="home" className="min-h-screen bg-paper">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-paper focus:px-4 focus:py-2">
        Skip to content
      </a>
      <Nav />
      <main id="main">
        <Hero />        {/* paper  */}
        <Problem />     {/* canvas */}
        <HowItWorks />  {/* paper  */}
        <Languages />   {/* canvas */}
        <Stories />     {/* paper  */}
        <Principle />   {/* setu   */}
        <Demo />        {/* paper  */}
        <Team />        {/* canvas */}
        <Faq />         {/* paper  */}
      </main>
      <Footer />        {/* canvas */}
    </div>
  );
}
