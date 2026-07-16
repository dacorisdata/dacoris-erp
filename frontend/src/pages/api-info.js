import { useState, useEffect } from "react";
import {
  Box, Typography, Paper, Chip, Divider, Grid, Card, CardContent,
  Table, TableHead, TableRow, TableCell, TableBody, Alert,
} from "@mui/material";
import Layout from "../components/Layout";
import { getUser } from "../lib/withAuth";

const ENDPOINTS = [
  {
    group: "Students",
    color: "#1F4E79",
    endpoints: [
      { method: "GET", path: "/api/v1/rms/students", desc: "List all students (with pagination)", params: "skip, limit, institution_id, level, status" },
      { method: "GET", path: "/api/v1/rms/students/{student_number}/journey", desc: "Get full 14-stage journey for a student", params: "student_number (path)" },
    ],
  },
  {
    group: "Supervisors",
    color: "#C55A11",
    endpoints: [
      { method: "GET", path: "/api/v1/rms/supervisors", desc: "List supervisors with assignment count", params: "None" },
    ],
  },
  {
    group: "Programmes",
    color: "#7030A0",
    endpoints: [
      { method: "GET", path: "/api/v1/rms/programmes", desc: "List all programmes with courses", params: "None" },
    ],
  },
  {
    group: "Health",
    color: "#1E6B3C",
    endpoints: [
      { method: "GET", path: "/api/v1/rms/health", desc: "Health check — returns status and institution info", params: "None" },
    ],
  },
];

const METHOD_COLOR = { GET: "success", POST: "primary", PUT: "warning", DELETE: "error" };

export default function ApiInfoPage() {
  const user = typeof window !== "undefined" ? getUser() : null;

  return (
    <Layout>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h5" sx={{ fontWeight: 700 }}>RMS Integration API</Typography>
        <Typography variant="body2" color="text.secondary">
          External API for Research Management System (RMS) integration
        </Typography>
      </Box>

      <Alert severity="info" sx={{ mb: 3 }}>
        All RMS endpoints require an <strong>X-API-Key</strong> header. API keys are issued per institution
        by the super administrator and printed to the backend logs on first seed.
      </Alert>

      <Grid container spacing={2.5}>
        <Grid item xs={12} md={5}>
          <Paper sx={{ p: 3, mb: 2.5 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 2 }}>Authentication</Typography>
            <Divider sx={{ mb: 2 }} />
            <Typography variant="body2" sx={{ mb: 1 }}>
              Include your institution API key in every request:
            </Typography>
            <Box sx={{ background: "#1E1E1E", borderRadius: 2, p: 2, fontFamily: "monospace", fontSize: 12, color: "#CE9178" }}>
              <span style={{ color: "#9CDCFE" }}>X-API-Key</span>: <span style={{ color: "#CE9178" }}>your-institution-api-key</span>
            </Box>
            <Typography variant="body2" sx={{ mt: 2, mb: 1 }}>Example request:</Typography>
            <Box sx={{ background: "#1E1E1E", borderRadius: 2, p: 2, fontFamily: "monospace", fontSize: 11, color: "#D4D4D4" }}>
              <div><span style={{ color: "#DCDCAA" }}>curl</span> -H <span style={{ color: "#CE9178" }}>"X-API-Key: YOUR_KEY"</span> \</div>
              <div>&nbsp;&nbsp;<span style={{ color: "#CE9178" }}>http://localhost/api/v1/rms/health</span></div>
            </Box>
          </Paper>

          <Paper sx={{ p: 3 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 2 }}>Response Format</Typography>
            <Divider sx={{ mb: 2 }} />
            <Box sx={{ background: "#1E1E1E", borderRadius: 2, p: 2, fontFamily: "monospace", fontSize: 11, color: "#D4D4D4", overflow: "auto" }}>
              <div>{"{"}</div>
              <div>&nbsp;&nbsp;<span style={{ color: "#9CDCFE" }}>"students"</span>: [...]</div>
              <div>&nbsp;&nbsp;<span style={{ color: "#9CDCFE" }}>"total"</span>: <span style={{ color: "#B5CEA8" }}>15</span>,</div>
              <div>&nbsp;&nbsp;<span style={{ color: "#9CDCFE" }}>"skip"</span>: <span style={{ color: "#B5CEA8" }}>0</span>,</div>
              <div>&nbsp;&nbsp;<span style={{ color: "#9CDCFE" }}>"limit"</span>: <span style={{ color: "#B5CEA8" }}>50</span></div>
              <div>{"}"}</div>
            </Box>
          </Paper>
        </Grid>

        <Grid item xs={12} md={7}>
          {ENDPOINTS.map((group) => (
            <Paper key={group.group} sx={{ p: 3, mb: 2 }}>
              <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 2 }}>
                <Box sx={{ width: 4, height: 20, borderRadius: 1, bgcolor: group.color }} />
                <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>{group.group}</Typography>
              </Box>
              {group.endpoints.map((ep) => (
                <Card key={ep.path} variant="outlined" sx={{ mb: 1.5 }}>
                  <CardContent sx={{ py: 1.5, "&:last-child": { pb: 1.5 } }}>
                    <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 0.5 }}>
                      <Chip
                        label={ep.method}
                        color={METHOD_COLOR[ep.method] || "default"}
                        size="small" sx={{ fontSize: 10, fontWeight: 800, minWidth: 44 }}
                      />
                      <Typography variant="body2" sx={{ fontFamily: "monospace", fontWeight: 600, fontSize: 12 }}>
                        {ep.path}
                      </Typography>
                    </Box>
                    <Typography variant="caption" color="text.secondary">{ep.desc}</Typography>
                    {ep.params !== "None" && (
                      <Typography variant="caption" display="block" color="text.secondary" sx={{ mt: 0.3 }}>
                        <strong>Params:</strong> {ep.params}
                      </Typography>
                    )}
                  </CardContent>
                </Card>
              ))}
            </Paper>
          ))}

          <Paper sx={{ p: 3 }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 2 }}>Stage Reference</Typography>
            <Table size="small">
              <TableHead>
                <TableRow sx={{ background: "#F0F4F8" }}>
                  <TableCell sx={{ fontWeight: 600, fontSize: 11 }}>#</TableCell>
                  <TableCell sx={{ fontWeight: 600, fontSize: 11 }}>Stage Name</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {[
                  "Admission & Registration", "Induction & Orientation", "Proposal Development",
                  "Ethics Review", "Supervisory Team Assignment", "Research Design & Literature Review",
                  "Data Collection", "Data Analysis", "Results Interpretation",
                  "Thesis Writing", "Internal Review", "External Examination",
                  "Revisions & Final Submission", "Graduation Clearance",
                ].map((name, i) => (
                  <TableRow key={i}>
                    <TableCell sx={{ fontSize: 11, fontWeight: 700, color: "primary.main" }}>{i + 1}</TableCell>
                    <TableCell sx={{ fontSize: 11 }}>{name}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Paper>
        </Grid>
      </Grid>
    </Layout>
  );
}
