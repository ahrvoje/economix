@echo off
rem One update: collects all data and writes one snapshot to data\
cd /d "%~dp0"
py -m collector.collect
