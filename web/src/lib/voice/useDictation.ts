import { useCallback, useEffect, useRef, useState } from "react";
import { isBrowserSttSupported, startBrowserStt, type BrowserSttHandle } from "./browserStt";

/** Short dictation into a text field with the browser's recogniser. */
export function useDictation(lang: string, onText: (text: string) => void) {
  const [listening, setListening] = useState(false);
  const [interim, setInterim] = useState("");
  const [error, setError] = useState<string | null>(null);
  const handleRef = useRef<BrowserSttHandle | null>(null);
  const onTextRef = useRef(onText);
  onTextRef.current = onText;
  const supported = isBrowserSttSupported();

  const stop = useCallback(() => {
    handleRef.current?.stop();
    handleRef.current = null;
    setListening(false);
    setInterim("");
  }, []);

  const start = useCallback(() => {
    setError(null);
    handleRef.current?.stop();
    const handle = startBrowserStt({
      lang,
      continuous: true,
      onInterim: (t) => setInterim(t),
      onFinal: (t) => {
        setInterim("");
        onTextRef.current(t);
      },
      onError: (e) => {
        if (e !== "no-speech" && e !== "aborted") setError(e);
        setListening(false);
      },
      onEnd: () => {
        setListening(false);
        setInterim("");
      },
    });
    if (handle) {
      handleRef.current = handle;
      setListening(true);
    }
  }, [lang]);

  const toggle = useCallback(() => (listening ? stop() : start()), [listening, start, stop]);

  useEffect(() => () => handleRef.current?.stop(), []);

  return { supported, listening, interim, error, start, stop, toggle };
}
