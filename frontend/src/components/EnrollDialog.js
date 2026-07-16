import { useEffect, useState } from "react";
import {
  Dialog, DialogTitle, DialogContent, DialogActions, Button, TextField,
  MenuItem, Box, Alert, CircularProgress, Typography,
} from "@mui/material";
import { lmsApi } from "../lib/api";

export default function EnrollDialog({ open, onClose, student, onEnrolled }) {
  const [courses, setCourses] = useState([]);
  const [courseId, setCourseId] = useState("");
  const [semester, setSemester] = useState(1);
  const [academicYear, setAcademicYear] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open || !student?.programme_id) return;
    setError("");
    setCourseId("");
    setAcademicYear(`${student.cohort_year}/${student.cohort_year + 1}`);
    lmsApi.getProgrammeCourses(student.programme_id).then(({ data }) => setCourses(data)).catch(() => {});
  }, [open, student]);

  async function handleSubmit() {
    setError("");
    setSaving(true);
    try {
      const { data } = await lmsApi.enrolStudent(student.id, {
        course_id: Number(courseId), semester: Number(semester), academic_year: academicYear,
      });
      onEnrolled?.(data);
      onClose();
    } catch (e) {
      setError(e?.response?.data?.detail || "Could not enrol student");
    }
    setSaving(false);
  }

  return (
    <Dialog open={open} onClose={onClose} maxWidth="xs" fullWidth>
      <DialogTitle>Enrol in a Course</DialogTitle>
      <DialogContent>
        <Box sx={{ display: "flex", flexDirection: "column", gap: 2, mt: 1 }}>
          {error && <Alert severity="error">{error}</Alert>}
          {!student?.programme_id ? (
            <Alert severity="warning">This student has no programme assigned yet — set one before enrolling in courses.</Alert>
          ) : (
            <>
              <TextField select label="Course" fullWidth value={courseId} onChange={(e) => setCourseId(e.target.value)}>
                {courses.map((c) => (
                  <MenuItem key={c.id} value={c.id}>{c.code} — {c.name}</MenuItem>
                ))}
              </TextField>
              <Box sx={{ display: "flex", gap: 2 }}>
                <TextField label="Semester" type="number" fullWidth value={semester} onChange={(e) => setSemester(e.target.value)} />
                <TextField label="Academic Year" fullWidth value={academicYear} onChange={(e) => setAcademicYear(e.target.value)} />
              </Box>
              <Typography variant="caption" color="text.secondary">
                Completing enough core-course credit automatically advances the Coursework journey stage.
              </Typography>
            </>
          )}
        </Box>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={handleSubmit} disabled={saving || !courseId}>
          {saving ? <CircularProgress size={20} /> : "Enrol"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
