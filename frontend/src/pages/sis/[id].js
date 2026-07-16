import { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/router";
import {
  Box, Typography, Paper, Chip, Divider, Button,
  Table, TableHead, TableRow, TableCell, TableBody, CircularProgress,
  Avatar,
} from "@mui/material";
import ArrowBackIcon from "@mui/icons-material/ArrowBack";
import PersonIcon from "@mui/icons-material/Person";
import AddCircleOutlineIcon from "@mui/icons-material/AddCircleOutline";
import Layout from "../../components/Layout";
import EnrollDialog from "../../components/EnrollDialog";
import JourneyStageEditDialog from "../../components/JourneyStageEditDialog";
import { sisApi } from "../../lib/api";
import { getUser } from "../../lib/withAuth";

const STAGE_NAMES = [
  "", "Admission & Registration", "Induction & Orientation", "Proposal Development",
  "Ethics Review", "Supervisory Team Assignment", "Research Design & Literature Review",
  "Data Collection", "Data Analysis", "Results Interpretation",
  "Thesis Writing", "Internal Review", "External Examination",
  "Revisions & Final Submission", "Graduation Clearance",
];

// Stages that are computed automatically from other modules (Coursework <-
// LMS enrolments, Supervisor Assignment <- HR supervisor assignments) and
// can't be edited by hand from here.
const DERIVED_STAGE_NUMBERS = [3, 4];

const STAGE_STATUS_COLOR = {
  not_started: "default", in_progress: "info", completed: "success", deferred: "warning", failed: "error",
};

const STUDENT_MANAGEMENT_ROLES = ["super_admin", "institution_admin", "staff"];
const STAGE_EDIT_ROLES = ["super_admin", "institution_admin", "staff", "supervisor"];

export default function StudentDetail() {
  const router = useRouter();
  const { id } = router.query;
  const [student, setStudent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [enrollOpen, setEnrollOpen] = useState(false);
  const [editingStage, setEditingStage] = useState(null);
  const user = getUser();

  const canEnroll = student && user && (
    STUDENT_MANAGEMENT_ROLES.includes(user.role) || user.id === student.user_id
  );
  const canEditStage = user && STAGE_EDIT_ROLES.includes(user.role);

  const load = useCallback(() => {
    if (!id) return;
    sisApi.getStudent(id).then(({ data }) => {
      setStudent(data);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, [id]);

  useEffect(() => { load(); }, [load]);

  if (loading) {
    return (
      <Layout>
        <Box sx={{ display: "flex", justifyContent: "center", mt: 10 }}>
          <CircularProgress />
        </Box>
      </Layout>
    );
  }

  if (!student) {
    return (
      <Layout>
        <Button startIcon={<ArrowBackIcon />} onClick={() => router.back()}>Back</Button>
        <Typography sx={{ mt: 2 }}>Student not found.</Typography>
      </Layout>
    );
  }

  const stages = student.journey_stages || [];
  const currentStage = student.current_stage || 1;

  return (
    <Layout>
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 2 }}>
        <Button startIcon={<ArrowBackIcon />} onClick={() => router.push("/sis")}>
          All Students
        </Button>
        {canEnroll && (
          <Button variant="contained" startIcon={<AddCircleOutlineIcon />} onClick={() => setEnrollOpen(true)}>
            Enrol in Course
          </Button>
        )}
      </Box>

      <EnrollDialog open={enrollOpen} onClose={() => setEnrollOpen(false)} student={student} onEnrolled={load} />
      <JourneyStageEditDialog
        open={!!editingStage}
        onClose={() => setEditingStage(null)}
        studentId={student.id}
        stage={editingStage}
        onUpdated={load}
      />

      <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2.5 }}>
        {/* Profile Card */}
        <Box sx={{ flex: "1 1 320px", minWidth: 300, maxWidth: 380 }}>
          <Paper sx={{ p: 3 }}>
            <Box sx={{ display: "flex", alignItems: "center", gap: 2, mb: 2 }}>
              <Avatar sx={{ width: 56, height: 56, bgcolor: "primary.main" }}>
                <PersonIcon fontSize="large" />
              </Avatar>
              <Box>
                <Typography variant="h6" sx={{ fontWeight: 700, lineHeight: 1.2 }}>
                  {student.first_name} {student.last_name}
                </Typography>
                <Typography variant="body2" color="text.secondary">{student.student_number}</Typography>
              </Box>
            </Box>
            <Divider sx={{ mb: 2 }} />
            {[
              ["Email", student.email],
              ["Institution", student.institution?.name],
              ["Programme", student.programme_name || "—"],
              ["Level", (student.degree_level || "").toUpperCase()],
              ["Study Mode", student.study_mode],
              ["Cohort Year", student.cohort_year],
              ["Nationality", student.nationality],
              ["Gender", student.gender],
              ["Expected Graduation", student.expected_graduation ? new Date(student.expected_graduation).toLocaleDateString("en-KE", { month: "short", year: "numeric" }) : "—"],
            ].map(([label, val]) => (
              <Box key={label} sx={{ display: "flex", justifyContent: "space-between", py: 0.7 }}>
                <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>{label}</Typography>
                <Typography variant="caption" sx={{ maxWidth: "55%", textAlign: "right" }}>{val || "—"}</Typography>
              </Box>
            ))}
            <Box sx={{ mt: 2 }}>
              <Chip
                label={student.status?.toUpperCase()}
                color={{ active: "success", suspended: "warning", graduated: "default", withdrawn: "error" }[student.status] || "default"}
                size="small"
              />
            </Box>
          </Paper>
        </Box>

        {/* Journey */}
        <Box sx={{ flex: "2 1 480px", minWidth: 320 }}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 2 }}>
              Research Journey — Current Stage: {currentStage} / 14
            </Typography>
            <Typography variant="caption" color="text.secondary" sx={{ display: "block", mb: 2 }}>
              Computed live from enrolment and supervisor-assignment records, plus milestones staff record as the
              candidate progresses — not a fixed static checklist.
            </Typography>

            <Box sx={{ display: "flex", gap: 0.5, flexWrap: "wrap", mb: 3 }}>
              {STAGE_NAMES.slice(1).map((name, i) => {
                const stageNum = i + 1;
                const stageData = stages.find((s) => s.stage_number === stageNum);
                const status = stageData?.status || "not_started";
                const bg =
                  status === "completed" ? "#70AD47" :
                  status === "in_progress" ? "#2E75B6" :
                  status === "failed" ? "#FF6B6B" :
                  status === "deferred" ? "#FFC000" : "#E0E0E0";
                return (
                  <Box
                    key={stageNum}
                    sx={{
                      width: 32, height: 32, borderRadius: 1, bgcolor: bg,
                      display: "flex", alignItems: "center", justifyContent: "center",
                      cursor: "default",
                    }}
                    title={`Stage ${stageNum}: ${name} (${status})`}
                  >
                    <Typography variant="caption" sx={{ color: status === "not_started" ? "#888" : "#fff", fontWeight: 700, fontSize: 10 }}>
                      {stageNum}
                    </Typography>
                  </Box>
                );
              })}
            </Box>

            <Box sx={{ display: "flex", gap: 1, mb: 3, flexWrap: "wrap" }}>
              {[["Completed", "#70AD47"], ["In Progress", "#2E75B6"], ["Deferred", "#FFC000"], ["Failed", "#FF6B6B"], ["Not Started", "#E0E0E0"]].map(([l, c]) => (
                <Box key={l} sx={{ display: "flex", alignItems: "center", gap: 0.5 }}>
                  <Box sx={{ width: 12, height: 12, borderRadius: 0.5, bgcolor: c }} />
                  <Typography variant="caption" color="text.secondary">{l}</Typography>
                </Box>
              ))}
            </Box>

            <Divider sx={{ mb: 2 }} />
            <Typography variant="subtitle2" sx={{ fontWeight: 600, mb: 1 }}>Stage Details</Typography>
            <Table size="small">
              <TableHead>
                <TableRow sx={{ background: "#F0F4F8" }}>
                  {["#", "Stage Name", "Status", "Start", "End", "Notes", ""].map((h) => (
                    <TableCell key={h} sx={{ fontWeight: 600, fontSize: 11 }}>{h}</TableCell>
                  ))}
                </TableRow>
              </TableHead>
              <TableBody>
                {STAGE_NAMES.slice(1).map((name, i) => {
                  const stageNum = i + 1;
                  const s = stages.find((x) => x.stage_number === stageNum);
                  const derived = DERIVED_STAGE_NUMBERS.includes(stageNum);
                  return (
                    <TableRow key={stageNum} sx={{ background: stageNum === currentStage ? "#EBF5FB" : "inherit" }}>
                      <TableCell sx={{ fontSize: 11, fontWeight: stageNum === currentStage ? 700 : 400 }}>{stageNum}</TableCell>
                      <TableCell sx={{ fontSize: 11 }}>
                        {name}{derived && <Typography component="span" variant="caption" color="text.secondary"> (auto)</Typography>}
                      </TableCell>
                      <TableCell>
                        <Chip
                          label={s?.status?.replace("_", " ") || "not started"}
                          color={STAGE_STATUS_COLOR[s?.status] || "default"}
                          size="small" sx={{ fontSize: 9, textTransform: "capitalize" }}
                        />
                      </TableCell>
                      <TableCell sx={{ fontSize: 10 }}>{s?.started_at ? new Date(s.started_at).toLocaleDateString() : "—"}</TableCell>
                      <TableCell sx={{ fontSize: 10 }}>{s?.completed_at ? new Date(s.completed_at).toLocaleDateString() : "—"}</TableCell>
                      <TableCell sx={{ fontSize: 10, maxWidth: 120, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                        {s?.notes || "—"}
                      </TableCell>
                      <TableCell>
                        {canEditStage && !derived && s && (
                          <Button size="small" onClick={() => setEditingStage(s)}>Update</Button>
                        )}
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </Paper>
        </Box>
      </Box>
    </Layout>
  );
}
