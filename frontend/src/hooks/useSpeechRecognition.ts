
import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

type RecognitionResult = {
  isFinal: boolean;
  0: {
    transcript: string;
  };
};

type RecognitionEvent = {
  resultIndex: number;
  results: ArrayLike<RecognitionResult>;
};

type RecognitionInstance = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;

  onstart: (() => void) | null;
  onend: (() => void) | null;

  onresult:
    | ((event: RecognitionEvent) => void)
    | null;

  onerror:
    | ((event: { error: string }) => void)
    | null;

  start: () => void;
  stop: () => void;
  abort: () => void;
};

type SpeechWindow = Window & {
  SpeechRecognition?: new () => RecognitionInstance;
  webkitSpeechRecognition?: new () => RecognitionInstance;
};

function detach(instance: RecognitionInstance) {
  instance.onstart = null;
  instance.onend = null;
  instance.onresult = null;
  instance.onerror = null;
}

export function useSpeechRecognition(
  onTranscript: (text: string) => void
) {
  const speechWindow = window as SpeechWindow;

  const Recognition =
    speechWindow.SpeechRecognition ||
    speechWindow.webkitSpeechRecognition;

  const supported = Boolean(Recognition);

  const recognition =
    useRef<RecognitionInstance | null>(null);

  const callback = useRef(onTranscript);

  const [listening, setListening] = useState(false);
  const [interim, setInterim] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    callback.current = onTranscript;
  }, [onTranscript]);

  const release = useCallback(() => {
    const instance = recognition.current;

    recognition.current = null;

    if (instance) {
      detach(instance);

      try {
        instance.abort();
      } catch {
        // Recognition may already have ended.
      }
    }
  }, []);

  useEffect(() => {
    return release;
  }, [release]);

  const cancel = useCallback(() => {
    release();
    setListening(false);
    setInterim("");
  }, [release]);

  function start(language = "en-IN") {
    if (!Recognition) {
      setError(
        "Speech recognition is unavailable. Type your message instead."
      );

      return;
    }

    if (recognition.current) return;

    setError("");
    setInterim("");

    const instance = new Recognition();

    recognition.current = instance;

    instance.lang = language;
    instance.continuous = false;
    instance.interimResults = true;

    instance.onstart = () => {
      if (recognition.current !== instance) return;

      setListening(true);
    };

    instance.onresult = event => {
      if (recognition.current !== instance) return;

      let partial = "";
      let final = "";

      for (
        let i = event.resultIndex;
        i < event.results.length;
        i++
      ) {
        const result = event.results[i];

        if (result.isFinal) {
          final += result[0].transcript + " ";
        } else {
          partial += result[0].transcript;
        }
      }

      setInterim(partial);

      if (final.trim()) {
        callback.current(final.trim());
      }
    };

    instance.onerror = event => {
      if (recognition.current !== instance) return;

      setError(
        event.error === "not-allowed"
          ? "Microphone permission denied."
          : `Speech recognition: ${event.error}`
      );

      cancel();
    };

    instance.onend = () => {
      if (recognition.current !== instance) return;

      detach(instance);

      recognition.current = null;

      setListening(false);
      setInterim("");
    };

    try {
      setListening(true);
      instance.start();
    } catch {
      cancel();
      setError("Unable to start microphone.");
    }
  }

  function stop() {
    try {
      recognition.current?.stop();
    } catch {
      cancel();
    }
  }

  return {
    supported,
    listening,
    interim,
    error,
    start,
    stop,
    cancel,
  };
}
