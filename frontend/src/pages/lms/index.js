import { useEffect, useState } from "react";
import {
  Box, Typography, Paper, Card, CardContent, Chip, Divider,
  Table, TableHead, TableRow, TableCell, TableBody, Tab, Tabs,
  Accordion, AccordionSummary, AccordionDetails, CircularProgress,
} from "@mui/material";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import Layout from "../../components/Layout";
import { lmsApi } from "../../lib/api";

const LEVEL_COLOR = { phd: "#7030A0", msc: "#1F4E79", mba: "#C55A11", pgdip: "#2E75B6" };

export default function LMSPage() {
  const [programmes, setProgrammes] = useState([]);
  const [stats, setStats] = useState(null);
  const [tab, setTab] = useState(0);
  const [loading, setLoading] = useState(true);
  const [coursesByProg, setCoursesByProg] = useState({});
  const [rulesByProg, setRulesByProg] = useState({});

  useEffect(() => {
    async function load() {
      try {
        const [p, s] = await Promise.all([lmsApi.getProgrammes(), lmsApi.getStats()]);
        setProgrammes(p.data);
        setStats(s.data);
      } catch {}
      setLoading(false);
    }
    load();
  }, []);

  async function loadCourses(progId) {
    if (coursesByProg[progId]) return;
    try {
      const [c, r] = await Promise.all([
        lmsApi.getProgrammeCourses(progId),
        lmsApi.getProgrammeRules(progId),
      ]);
      setCoursesByProg((prev) => ({ ...prev, [progId]: c.data }));
      setRulesByProg((prev) => ({ ...prev, [progId]: r.data }));
    } catch {}
  }

  return (
    <Layout>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h5" sx={{ fontWeight: 700 }}>Learning Management System</Typography>
        <Typography variant="body2" color="text.secondary">Programmes, courses, and academic rules</Typography>
      </Box>

      {stats && (
        <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2, mb: 3 }}>
          {[
            ["Programmes", stats.total_programmes],
            ["Courses", stats.total_courses],
            ["Enrolments", stats.total_enrolments],
            ["Active Enrolments", stats.active_enrolments],
          ].map(([label, val]) => (
            <Paper key={label} sx={{ p: 2, textAlign: "center", flex: "1 1 200px", minWidth: 160 }}>
              <Typography variant="h4" color="primary" sx={{ fontWeight: 800 }}>{val ?? "—"}</Typography>
              <Typography variant="body2" color="text.secondary">{label}</Typography>
            </Paper>
          ))}
        </Box>
      )}

      <Paper sx={{ mb: 2 }}>
        <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ borderBottom: 1, borderColor: "divider", px: 2 }}>
          <Tab label="Programmes" />
          <Tab label="Courses & Rules" />
        </Tabs>

        {tab === 0 && (
          <Box sx={{ p: 2 }}>
            {loading ? (
              <Box sx={{ textAlign: "center", py: 4 }}><CircularProgress /></Box>
            ) : (
              <Box sx={{ display: "flex", flexWrap: "wrap", gap: 2 }}>
                {programmes.map((prog) => (
                  <Box key={prog.id} sx={{ flex: "1 1 300px", minWidth: 260, maxWidth: 400 }}>
                    <Card variant="outlined" sx={{ height: "100%" }}>
                      <CardContent>
                        <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", mb: 1 }}>
                          <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>{prog.code}</Typography>
                          <Chip
                            label={(prog.degree_level || "").toUpperCase()}
                            size="small"
                            sx={{ bgcolor: LEVEL_COLOR[prog.degree_level] || "#999", color: "#fff", fontSize: 10, fontWeight: 700 }}
                          />
                        </Box>
                        <Typography variant="body2" sx={{ mb: 1 }}>{prog.name}</Typography>
                        <Divider sx={{ mb: 1 }} />
                        <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}>
                          <Chip label={`${prog.duration_years}yr${prog.duration_years > 1 ? "s" : ""}`} size="small" variant="outlined" />
                          <Chip label={prog.mode || "full_time"} size="small" variant="outlined" />
                          <Chip label={prog.institution?.short_code} size="small" variant="outlined" color="primary" />
                        </Box>
                        {prog.description && (
                          <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 1 }}>
                            {prog.description}
                          </Typography>
                        )}
                      </CardContent>
                    </Card>
                  </Box>
                ))}
              </Box>
            )}
          </Box>
        )}

        {tab === 1 && (
          <Box sx={{ p: 2 }}>
            {loading ? (
              <Box sx={{ textAlign: "center", py: 4 }}><CircularProgress /></Box>
            ) : (
              programmes.map((prog) => (
                <Accordion key={prog.id} onChange={(_, open) => open && loadCourses(prog.id)}>
                  <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                    <Box sx={{ display: "flex", gap: 1.5, alignItems: "center" }}>
                      <Chip
                        label={(prog.degree_level || "").toUpperCase()} size="small"
                        sx={{ bgcolor: LEVEL_COLOR[prog.degree_level] || "#999", color: "#fff", fontSize: 10 }}
                      />
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>{prog.code} — {prog.name}</Typography>
                      <Chip label={prog.institution?.short_code} size="small" variant="outlined" color="primary" />
                    </Box>
                  </AccordionSummary>
                  <AccordionDetails>
                    <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600, display: "block", mb: 1 }}>
                      COURSES
                    </Typography>
                    {coursesByProg[prog.id] ? (
                      <Table size="small" sx={{ mb: 2 }}>
                        <TableHead>
                          <TableRow sx={{ background: "#F0F4F8" }}>
                            {["Code", "Name", "Credits", "Type", "Year", "Semester"].map((h) => (
                              <TableCell key={h} sx={{ fontWeight: 600, fontSize: 11 }}>{h}</TableCell>
                            ))}
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {coursesByProg[prog.id].map((c) => (
                            <TableRow key={c.id}>
                              <TableCell sx={{ fontFamily: "monospace", fontSize: 11 }}>{c.code}</TableCell>
                              <TableCell sx={{ fontSize: 12 }}>{c.name}</TableCell>
                              <TableCell sx={{ fontSize: 12 }}>{c.credits}</TableCell>
                              <TableCell>
                                <Chip label={c.course_type} size="small" variant="outlined" sx={{ fontSize: 10 }} />
                              </TableCell>
                              <TableCell sx={{ fontSize: 12 }}>{c.year_of_study}</TableCell>
                              <TableCell sx={{ fontSize: 12 }}>{c.semester || "—"}</TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    ) : <Typography variant="caption">Loading courses…</Typography>}

                    {rulesByProg[prog.id] && rulesByProg[prog.id].length > 0 && (
                      <>
                        <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600, display: "block", mb: 1 }}>
                          PROGRAMME RULES
                        </Typography>
                        <Table size="small">
                          <TableHead>
                            <TableRow sx={{ background: "#F0F4F8" }}>
                              {["Type", "Min Credits", "Max Credits", "Min Stage", "Required"].map((h) => (
                                <TableCell key={h} sx={{ fontWeight: 600, fontSize: 11 }}>{h}</TableCell>
                              ))}
                            </TableRow>
                          </TableHead>
                          <TableBody>
                            {rulesByProg[prog.id].map((r) => (
                              <TableRow key={r.id}>
                                <TableCell sx={{ fontSize: 12 }}>{r.rule_type}</TableCell>
                                <TableCell sx={{ fontSize: 12 }}>{r.min_credits ?? "—"}</TableCell>
                                <TableCell sx={{ fontSize: 12 }}>{r.max_credits ?? "—"}</TableCell>
                                <TableCell sx={{ fontSize: 12 }}>{r.minimum_stage ?? "—"}</TableCell>
                                <TableCell sx={{ fontSize: 12 }}>{r.is_required ? "Yes" : "No"}</TableCell>
                              </TableRow>
                            ))}
                          </TableBody>
                        </Table>
                      </>
                    )}
                  </AccordionDetails>
                </Accordion>
              ))
            )}
          </Box>
        )}
      </Paper>
    </Layout>
  );
}
