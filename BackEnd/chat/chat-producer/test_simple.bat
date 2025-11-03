@echo off
echo ================================================
echo 이미지 메시지 테스트 시작
echo ================================================
echo.
echo 사용법:
echo   test_simple.bat [project_id] [user_id]
echo.
echo 예시:
echo   test_simple.bat 1 23
echo.
if "%1"=="" (
    echo 프로젝트 ID와 사용자 ID를 입력하세요!
    echo 예: test_simple.bat 1 23
    pause
    exit /b
)
if "%2"=="" (
    echo 사용자 ID를 입력하세요!
    echo 예: test_simple.bat %1 23
    pause
    exit /b
)
echo.
echo 프로젝트 ID: %1
echo 사용자 ID: %2
echo.
python test_image_message.py --project_id %1 --user_id %2
pause

