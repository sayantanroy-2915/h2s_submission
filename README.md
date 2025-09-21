This program is executed in Google Cloud Platform

Uses Vertex AI, ADK, and Places API (New)

First the necessary services to be enabled
```
gcloud services enable cloudresourcemanager.googleapis.com \
                       servicenetworking.googleapis.com \
                       run.googleapis.com \
                       cloudbuild.googleapis.com \
                       cloudfunctions.googleapis.com \
                       aiplatform.googleapis.com \
                       sqladmin.googleapis.com \
                       compute.googleapis.com 
```

To run the agent
```uv run adk web```