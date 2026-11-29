import { api } from "./api";

/** Download a prescription PDF. The PDF address is signed and lasts 5 minutes, so ask for a fresh one each time.
 *  Works for the patient's own kiosk (its visit secret) and for a signed-in doctor. */
export async function downloadPrescription(sessionId: number): Promise<void> {
  const { url } = await api.post<{ url: string }>(`/sessions/${sessionId}/prescription-link`);
  // The server answers with an attachment, so the page stays where it is and the browser saves the file.
  window.location.assign(url);
}
