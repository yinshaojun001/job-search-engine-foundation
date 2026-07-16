const API_BASE = import.meta.env.VITE_API_BASE || "/api";

export async function createTask(formData: FormData) {
  const res = await fetch(`${API_BASE}/tasks`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getTaskStatus(taskId: string) {
  const res = await fetch(`${API_BASE}/tasks/${taskId}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getReport(taskId: string) {
  const res = await fetch(`${API_BASE}/tasks/${taskId}/report`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
