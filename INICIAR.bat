@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set TENTATIVAS=0
echo === Candle Lab ===
echo.

call :procurar_python
if defined PY goto biblioteca
echo Instalando o Python (so na primeira vez). Responda o que o Windows perguntar.
winget install -e --id Python.Python.3.14 --source winget
call :procurar_python
if not defined PY goto sem_python

:biblioteca
%PY% -c "import MetaTrader5" >nul 2>&1 && goto metatrader
echo Instalando a biblioteca do MetaTrader 5 (so na primeira vez)...
%PY% -m pip install MetaTrader5
if errorlevel 1 goto erro_pip

:metatrader
rem QR code do celular; se falhar, o painel mostra so o endereco
%PY% -c "import segno" >nul 2>&1 || %PY% -m pip install segno
if exist "%ProgramFiles%\MetaTrader 5\terminal64.exe" goto abrir_meta
if exist "%APPDATA%\MetaTrader 5\terminal64.exe" goto abrir_meta
echo Baixando o instalador do MetaTrader 5 (site oficial)...
curl -fL -o "%TEMP%\mt5setup.exe" https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5setup.exe
if errorlevel 1 goto erro_mt5
start /wait "" "%TEMP%\mt5setup.exe"
echo.
echo Abra o MetaTrader 5 e crie a conta DEMO:
echo Arquivo, Abrir uma conta, MetaQuotes, conta demo.
echo Quando a conta estiver conectada, volte aqui e aperte uma tecla.
pause >nul
goto precos

:abrir_meta
rem se o MetaTrader estiver fechado, abre
tasklist /fi "imagename eq terminal64.exe" | find /i "terminal64.exe" >nul && goto precos
echo Abrindo o MetaTrader 5...
if exist "%ProgramFiles%\MetaTrader 5\terminal64.exe" (start "" "%ProgramFiles%\MetaTrader 5\terminal64.exe") else start "" "%APPDATA%\MetaTrader 5\terminal64.exe"
rem espera ele conectar na conta
timeout /t 10 /nobreak >nul

:precos
echo Baixando os precos...
%PY% atualizar.py
if not errorlevel 1 goto abrir
set /a TENTATIVAS+=1
if %TENTATIVAS% GEQ 3 goto desistir
echo.
echo Abra o MetaTrader 5, confira se a conta DEMO esta conectada e aperte uma tecla para tentar de novo.
pause >nul
goto precos

:abrir
echo Abrindo o painel...
%PY% robo.py
if errorlevel 1 (pause & exit /b 1)
exit /b 0

:desistir
echo Nao deu para baixar os precos. Veja "Problemas comuns" em docs\GUIA.md
pause
exit /b 1

:sem_python
echo Nao consegui instalar o Python. Instale por https://www.python.org/downloads/ e rode de novo.
pause
exit /b 1

:erro_pip
echo Nao consegui instalar a biblioteca. Confira a internet e rode de novo.
pause
exit /b 1

:erro_mt5
echo Nao consegui baixar o MetaTrader 5. Baixe em https://www.metatrader5.com/pt/download
pause
exit /b 1

:procurar_python
set "PY="
py -3.14 -c "0" >nul 2>&1 && set "PY=py -3.14"
if not defined PY if exist "%LocalAppData%\Programs\Python\Python314\python.exe" set PY="%LocalAppData%\Programs\Python\Python314\python.exe"
if not defined PY py -3 -c "0" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "0" >nul 2>&1 && set "PY=python"
exit /b 0
