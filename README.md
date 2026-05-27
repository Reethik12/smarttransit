# Chennai Transit Graph Monitor

Local full-stack website for:

- Module 1: Graph-Based Public Transportation Network Modeling
- Module 2: Real-Time Public Transportation Monitoring System
- Algorithm-based arrival-time prediction using graph and optimization techniques

## Run

Double-click `run-website.bat`, or run it from Command Prompt.

- Frontend: http://127.0.0.1:3000
- Backend API: http://127.0.0.1:8000/api/health

The app uses `data/stopdata.csv` and `data/routedata1.csv`. All CSV stops are loaded for search, including smaller stops. Live tracking is a deterministic simulation derived from the route graph because no real MTC GPS feed was provided.
