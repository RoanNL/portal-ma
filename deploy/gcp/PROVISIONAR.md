# Provisionamento Google Cloud — Portal MA (São Paulo)

Pré-requisito: instalar o [Google Cloud CLI (`gcloud`)](https://cloud.google.com/sdk/docs/install) e autenticar com `gcloud auth login`.

## 1. Variáveis iniciais (PowerShell)

```powershell
$PROJECT_ID = "portal-ma-prod"          # troque pelo ID do projeto no GCP
$REGION     = "southamerica-east1"      # São Paulo (LGPD)
$DB_PASS    = "TROQUE_POR_SENHA_FORTE"  # gere com 24+ caracteres (sem @ ou / para simplificar a URL)

gcloud config set project $PROJECT_ID