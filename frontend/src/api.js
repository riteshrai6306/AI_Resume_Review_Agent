import axios from "axios";

const API_BASE = "http://localhost:8000";

export async function reviewResume(resumeFile, jobDescription) {
  const formData = new FormData();
  formData.append("resume", resumeFile);
  formData.append("job_description", jobDescription);

  const response = await axios.post(`${API_BASE}/review`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });

  return response.data; // ReviewResponse shape: { success, report, error }
}