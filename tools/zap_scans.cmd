@echo off
REM DAST - OWASP ZAP (Docker) contre l'environnement Docker "biblio-propre" (service app:8000).
REM Authentification : variable d'environnement ZAP_AUTH_HEADER_VALUE="Bearer jeton" (jamais affichee).
REM -silent : ZAP ne contacte pas Internet (pas de mise a jour des modules).
REM Codes de sortie ZAP : 0 = aucune alerte, 1 = au moins un FAIL, 2 = au moins un WARN.
REM Usage : tools\zap_scans.cmd full NOM   ou   tools\zap_scans.cmd api NOM
if "%1"=="full" (
  docker run --rm --network biblio-propre_default -e ZAP_AUTH_HEADER_VALUE -e ZAP_AUTH_HEADER_SITE ^
    -v "%CD%\reports\zap:/zap/wrk:rw" zaproxy/zap-stable zap-full-scan.py -t http://app:8000 -m 3 ^
    -r %2.html -J %2.json -w %2.md ^
    -z "-silent -config scanner.maxScanDurationInMins=20"
  exit /b %ERRORLEVEL%
)
if "%1"=="api" (
  docker run --rm --network biblio-propre_default -e ZAP_AUTH_HEADER_VALUE -e ZAP_AUTH_HEADER_SITE ^
    -v "%CD%\reports\zap:/zap/wrk:rw" zaproxy/zap-stable zap-api-scan.py -t http://app:8000/openapi.json ^
    -f openapi -r %2.html -J %2.json -w %2.md ^
    -z "-silent -config scanner.maxScanDurationInMins=15"
  exit /b %ERRORLEVEL%
)
