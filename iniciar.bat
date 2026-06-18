@echo off
echo Iniciando Gerador de Personagens D&D 5e...
echo.
echo Portas:
echo   ChromaDB  : http://localhost:8002
echo   Backend   : http://localhost:8003
echo   Frontend  : http://localhost:8502
echo.
echo NOTA: O consultor-regras-dnd NAO precisa estar rodando.
echo       Os dados do vault (vault_items.json, vault_rules.json) serao
echo       carregados automaticamente da pasta do consultor.
echo.
docker compose up -d
echo.
echo Aguardando inicializacao...
timeout /t 5 /nobreak > nul
echo.
echo Abrindo interface...
start http://localhost:8502
echo.
echo Use parar.bat para encerrar.
