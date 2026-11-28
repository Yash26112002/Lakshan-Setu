// 16 kHz mono WAV recorder using Web Audio API + ScriptProcessorNode.
// Used in Sarvam mode (press-to-talk, one clip at a time, max 29 s).

const TARGET_SAMPLE_RATE = 16_000;
const MAX_DURATION_S = 29; // stay under the 30 s Sarvam REST limit

export interface WavRecorderHandle {
  /** Stop recording, encode, and return a WAV blob ready to POST. */
  stop: () => Promise<Blob>;
  /** Cancel immediately without encoding — used for cleanup on unmount. */
  cancel: () => void;
}

export async function startWavRecorder(): Promise<WavRecorderHandle> {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });

  // Request 16 kHz; Chrome/Edge will resample internally. Fall back to native rate if refused.
  let ctx: AudioContext;
  try {
    ctx = new AudioContext({ sampleRate: TARGET_SAMPLE_RATE });
  } catch {
    ctx = new AudioContext();
  }

  const source = ctx.createMediaStreamSource(stream);
  // ScriptProcessorNode is deprecated but widely supported and simple.
  // bufferSize 4096 gives ~256 ms latency at 16 kHz — acceptable for press-to-talk.
  const processor = ctx.createScriptProcessor(4096, 1, 1);

  const chunks: Float32Array[] = [];
  let totalSamples = 0;
  const maxSamples = Math.round(MAX_DURATION_S * ctx.sampleRate);
  let done = false;

  processor.onaudioprocess = (e) => {
    if (done || totalSamples >= maxSamples) return;
    const data = e.inputBuffer.getChannelData(0);
    const take = Math.min(data.length, maxSamples - totalSamples);
    chunks.push(data.slice(0, take));
    totalSamples += take;
  };

  source.connect(processor);
  processor.connect(ctx.destination); // must connect to keep the node running

  const cleanup = () => {
    done = true;
    try { source.disconnect(); } catch { /* ignore */ }
    try { processor.disconnect(); } catch { /* ignore */ }
    void ctx.close();
    stream.getTracks().forEach((t) => t.stop());
  };

  return {
    stop: () =>
      new Promise<Blob>((resolve) => {
        cleanup();
        const totalLen = chunks.reduce((n, c) => n + c.length, 0);
        const merged = new Float32Array(totalLen);
        let offset = 0;
        for (const c of chunks) {
          merged.set(c, offset);
          offset += c.length;
        }
        resolve(encodeWav(merged, ctx.sampleRate));
      }),

    cancel: () => {
      cleanup();
      chunks.length = 0;
    },
  };
}

// ── WAV encoding (16-bit PCM, mono) ──────────────────────────────────────────

function encodeWav(samples: Float32Array, sampleRate: number): Blob {
  const dataBytes = samples.length * 2;
  const buf = new ArrayBuffer(44 + dataBytes);
  const v = new DataView(buf);

  str4(v, 0, "RIFF");
  v.setUint32(4, 36 + dataBytes, true);
  str4(v, 8, "WAVE");
  str4(v, 12, "fmt ");
  v.setUint32(16, 16, true);               // subchunk1 size (PCM)
  v.setUint16(20, 1, true);                // audio format = PCM
  v.setUint16(22, 1, true);                // mono
  v.setUint32(24, sampleRate, true);
  v.setUint32(28, sampleRate * 2, true);   // byte rate
  v.setUint16(32, 2, true);                // block align
  v.setUint16(34, 16, true);               // bits per sample
  str4(v, 36, "data");
  v.setUint32(40, dataBytes, true);

  let off = 44;
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    v.setInt16(off, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    off += 2;
  }

  return new Blob([buf], { type: "audio/wav" });
}

function str4(v: DataView, offset: number, s: string): void {
  for (let i = 0; i < 4; i++) v.setUint8(offset + i, s.charCodeAt(i));
}
