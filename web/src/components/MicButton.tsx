import { useEffect } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { Mic, MicOff } from "lucide-react";

interface MicButtonProps {
  listening: boolean;
  disabled?: boolean;
  onToggle: () => void;
}

export function MicButton({ listening, disabled, onToggle }: MicButtonProps) {
  const prefersReducedMotion = useReducedMotion();

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.code !== "Space") return;
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "BUTTON") return;
      e.preventDefault();
      if (!disabled) onToggle();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [disabled, onToggle]);

  return (
    <div className="relative flex items-center justify-center">
      {listening && !prefersReducedMotion && (
        <motion.span
          aria-hidden="true"
          className="absolute w-32 h-32 rounded-full bg-danger/30"
          initial={{ scale: 1, opacity: 0.6 }}
          animate={{ scale: 1.45, opacity: 0 }}
          transition={{ duration: 1.2, repeat: Infinity, ease: "easeOut" }}
        />
      )}
      <button
        type="button"
        disabled={disabled}
        onClick={onToggle}
        aria-label={listening ? "माइक बंद करें" : "माइक चालू करें"}
        className={`relative z-10 w-32 h-32 rounded-full flex items-center justify-center text-white shadow-lg transition-colors focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-primary/40 disabled:opacity-50 ${
          listening ? "bg-danger hover:bg-danger/90" : "bg-primary hover:bg-primary/90"
        }`}
      >
        {listening ? <MicOff className="w-12 h-12" /> : <Mic className="w-12 h-12" />}
      </button>
    </div>
  );
}
