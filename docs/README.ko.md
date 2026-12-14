# PeriGauge · Windows용 무선 주변기기 배터리 모니터

[简体中文](../README.md)　·　[日本語](README.ja.md)　·　[English](README.en.md)　·　**한국어**

[![Windows 검사](https://github.com/Akkitoe/PeriGauge/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Akkitoe/PeriGauge/actions/workflows/ci.yml)
[![사전 릴리스를 포함한 최신 버전](https://img.shields.io/github/v/release/Akkitoe/PeriGauge?include_prereleases&color=cfff00&label=version)](https://github.com/Akkitoe/PeriGauge/releases)
[![전체 첨부 파일 누적 다운로드 수](https://img.shields.io/github/downloads/Akkitoe/PeriGauge/total?color=cfff00&label=downloads)](https://github.com/Akkitoe/PeriGauge/releases)

무선 마우스, 키보드, 헤드셋의 배터리 잔량을 한 화면에서 확인하세요. 지원되는 **2.4 GHz 수신기**와 **표준 HID 배터리 필드**에서 값을 읽어 시스템 트레이에 표시하고 잔량이 부족하면 알려 줍니다. Windows에 저장된 블루투스 기록은 별도 탭에 표시합니다.

**[↓ Windows x64 무설치 버전 다운로드](https://github.com/Akkitoe/PeriGauge/releases/download/v0.4.0/PeriGauge-0.4.0-win64.exe)**　·　[v0.4.0 미리 보기](https://github.com/Akkitoe/PeriGauge/releases/tag/v0.4.0)　·　[SHA-256](https://github.com/Akkitoe/PeriGauge/releases/download/v0.4.0/PeriGauge-0.4.0-SHA256.txt)

Windows 10 / 11 x64　·　[MIT](../LICENSE)　·　서명되지 않음　·　[다운로드 검증](../CODE_SIGNING.md)

<p align="center">
  <a href="images/ko/dashboard.png"><img src="images/ko/demo.gif" width="480" alt="새로 고침 후 기기가 두 대에서 네 대로 늘어나고 배터리 기록을 여는 모습"></a>
</p>

예시 데이터를 사용한 화면입니다. 키보드와 게임패드는 배치를 보여 주기 위한 예시입니다. [정지 화면 보기](images/ko/dashboard.png)

**[지원 기기 확인](compatibility.md)**　·　[기기 또는 잔량 오류 제보](https://github.com/Akkitoe/PeriGauge/issues/new?template=device.yml)

Razer DeathAdder V2 X HyperSpeed와 HECATE G5 Max 무선 버전에서 잔량을 직접 확인했습니다. 등록된 USB ID 조합 136개에는 검증 대기 중인 항목도 있습니다.

## 처음 사용하기

1. 위 다운로드 링크 또는 **Releases → v0.4.0 → Assets**에서 `PeriGauge-0.4.0-win64.exe`를 받으세요. 네 언어가 모두 들어 있으며 Python을 따로 설치할 필요가 없습니다.
2. EXE를 계속 사용할 폴더에 저장합니다. 이 미리 보기 버전에는 코드 서명이 없으므로 배포 출처를 확인하세요. `PeriGauge-0.4.0-SHA256.txt`도 다운로드한 뒤 같은 폴더에서 PowerShell을 열고 아래 명령을 실행하면 파일을 검증할 수 있습니다. 같은 파일 이름의 해시값과 일치하지 않으면 실행하지 마세요.
3. 수신기를 연결하고 주변기기의 전원을 켠 뒤 2.4 GHz 모드를 선택합니다. EXE를 두 번 클릭하고 첫 검색이 끝날 때까지 기다립니다. 기본 갱신 주기는 1분입니다. 바로 확인하려면 **F5**를 누르거나 **새로 고침**을 클릭합니다.
4. 처음에는 Windows 표시 언어를 따르며 지원하지 않는 언어에서는 영어로 열립니다. **프로필**과 **기록 및 알림** 창을 닫고 하단 연두색 막대에서 새로 고침 간격 왼쪽의 **简体中文 / 日本語 / English / 한국어** 중 하나를 고릅니다. 선택한 언어는 저장되며 기기 이름은 원래 표기를 유지합니다.
5. **바탕 화면 바로 가기**를 누르면 다음부터 쉽게 실행할 수 있습니다. **트레이에 유지**를 선택한 뒤 창을 닫으면 백그라운드에서 계속 동작합니다. 트레이 아이콘을 왼쪽 클릭하면 갱신되고 오른쪽 클릭하면 창이 열립니다. 완전히 끝내려면 **종료**를 누르세요. **로그인 시 시작**을 켜면 다음 로그인부터 트레이에서 시작합니다.

```powershell
Get-FileHash .\PeriGauge-0.4.0-win64.exe -Algorithm SHA256
```

## 화면 읽기

| 기기 한 대 | 기기 네 대 |
|:---:|:---:|
| ![잔량을 크게 표시한 화면](images/ko/single.png) | ![충전 중인 기기와 배터리가 부족한 기기](images/ko/multiple.png) |

한 대는 잔량을 크게 표시하고 두 대는 화면을 위아래로 나눕니다. 서너 대는 행으로 표시하며 기기가 더 많으면 스크롤할 수 있습니다. 행에 마우스를 올리면 하단에서 세부 정보를 확인할 수 있습니다. 번개 표시는 충전 중, 빨간 숫자는 배터리 부족을 뜻합니다. 오른쪽 아래에서 **수동** 또는 30초부터 30분까지의 갱신 간격을 선택하세요.

| 탭 | 표시 내용 |
|---|---|
| 기기 | 최근 검색에서 읽은 백분율, 기기가 제공하는 잔량 단계 또는 전압입니다. **응답 없음**은 읽기 방식이 일치했지만 유효한 값이 돌아오지 않은 상태입니다. 대시 기호는 잔량을 알 수 없다는 뜻입니다. |
| 블루투스 기록 | Windows가 저장한 클래식 블루투스 또는 BLE 값입니다. 연결이 끊겨도 남아 있을 수 있으니 기록 시각을 확인하세요. |
| 미지원 | 일치하는 프로토콜이나 표준 배터리 필드가 없는 HID 인터페이스입니다. PC 내장 기기도 포함될 수 있습니다. |

**지원 범위**　지원되는 표준 HID 배터리 필드는 제조사와 관계없이 읽을 수 있습니다. 기본 목록에는 Razer, HECATE, Logitech HID++, ASUS, ATK, VGN, VXE, DARKRIM 등의 일부 기기에 해당하는 **USB VID/PID 조합 136개**가 있습니다. 한 모델이 여러 ID를 사용할 수 있습니다. 0.2 버전에서 실제 기기로 검증한 모델은 Razer DeathAdder V2 X HyperSpeed와 HECATE G5 Max 무선 버전입니다. 다른 항목은 추가 검증이 필요합니다. 펌웨어와 연결 방식에 따라 결과가 달라질 수 있습니다.

## 사용 시간 기록과 알림 설정

<p align="center"><img src="images/ko/insights.png" alt="기록 및 알림 창의 24시간 예시 그래프와 20% 알림 설정" width="700"></p>

1. **기록 및 알림**에서 이 PC에 잔량을 저장하는 옵션을 켜고 **적용**을 누릅니다. 기본값은 꺼짐입니다. 창이나 트레이에서 갱신할 때 직접 읽은 백분율만 저장합니다.
2. 기기와 **24시간, 7일, 30일** 중 원하는 기간을 고릅니다. 흰색 선은 충전, 연두색 선은 방전을 나타냅니다. 기록 중에는 30일이 지난 데이터가 자동으로 삭제됩니다. 기록을 끄면 수집이 일시 정지되고, **기록 지우기**를 누르면 모든 기기의 저장된 기록이 삭제됩니다.
3. 배터리 부족 알림의 기본값은 **20%**입니다. 1~99로 변경하거나 0으로 설정해 끌 수 있습니다. 충전 중에는 알리지 않습니다. 충전을 시작하거나 잔량이 설정값보다 3%포인트 높은 수준까지 회복되면 다시 알림을 받을 수 있습니다. 상한은 100%입니다. 예를 들어 20% 알림을 받은 뒤 23%로 올라갔다가 다시 20%가 되면 알림이 울립니다. 재시작하거나 설정값을 바꿔도 알림 상태가 초기화됩니다.

**남은 시간이 표시되지 않는 이유**　최근 연속 방전 구간에서 30분 이상에 걸쳐 최소 4회 기록되고 잔량이 3%포인트 이상 줄어야 합니다. 충전하거나 잔량이 오르거나 기록 간격이 40분을 넘거나 한 번에 15%포인트 넘게 줄면 새 구간으로 계산합니다. 15분 이상 떨어진 기록 쌍의 소모 속도 중앙값을 사용하므로 실제 사용 시간은 사용 패턴에 따라 달라집니다.

## 기기 추가 및 문제 해결

<p align="center"><img src="images/ko/profiles.png" alt="프로필 창의 내장 목록과 보고서 선택 및 읽기 테스트 단계" width="700"></p>

- **응답이 없을 때**　절전 상태를 해제하고 페어링과 무선 모드를 확인한 뒤 F5를 누릅니다. G5 Max는 HECATE 앱을 한 번 열고 다시 갱신해 보세요. 전압이나 단계만 제공하는 기기는 원래 단위로 표시됩니다.
- **모델이 없을 때**　**프로필**에서 기본 목록을 확인합니다. 등록된 설정은 자동 적용됩니다. 미등록 USB 공급업체 인터페이스라면 **JSON 가져오기**를 누르거나 보고서를 선택하고 확인된 오프셋, 최댓값과 선택 사항인 접두사를 입력합니다. 0번 바이트는 보고서 ID이며 오프셋 1은 첫 데이터 바이트입니다.
- **프로필 검증**　**읽기 테스트**를 누르고 제조사 앱과 대조합니다. 잔량이 변한 뒤 다시 확인하고 **저장 및 활성화**를 누르세요. **사용자 프로필 삭제**로 되돌릴 수 있습니다. 직접 읽을 수 있는 알려진 1바이트 필드만 지원하며 미지의 프로토콜을 자동으로 분석하지 않습니다. [설정 예시](../community/README.md)를 참고하세요.
- **문제 제보**　**진단 내보내기** 결과에서 대상 기기의 ID, 용도, 보고서 길이만 남기고 Windows 및 펌웨어 버전, 연결 방식과 재현 절차를 적어 주세요. 전체 기기 목록, 원본 보고서, 개인정보가 담긴 이름과 토큰은 공개하지 마세요.
- **이전 버전이 열릴 때**　기존 앱에서 **로그인 시 시작**을 끄고 **종료**를 누릅니다. 새 파일을 실행하고 자동 시작을 다시 설정합니다. 바로 가기가 예전 파일을 가리키면 대상을 확인한 뒤 이전 PeriGauge 바로 가기를 삭제하고 다시 만듭니다. Windows 화면 배율을 변경한 뒤에도 앱을 다시 시작하세요.

## 명령줄과 로컬 데이터

창 모드 EXE에서 한 번만 조회할 때는 `--output`을 사용합니다. 기존 파일을 덮어쓰지 않으므로 실행할 때마다 새 파일 이름을 지정하세요.

```powershell
.\PeriGauge-0.4.0-win64.exe --lang ko --once --output battery.txt
.\PeriGauge-0.4.0-win64.exe --diagnose --output interfaces.json
```

| 옵션 | 용도 |
|---|---|
| `--lang ko` | 이번 실행에만 언어를 지정합니다. `zh`, `ja`, `en`, `ko` 중에서 선택합니다. 시작 옵션을 바꾸려면 실행 중인 창에서 먼저 **종료**를 누르세요. |
| `--once` / `--json` | 텍스트 또는 기기 이름과 캐시가 포함된 JSON을 한 번 출력합니다. 기록에는 저장하지 않습니다. JSON 필드는 모든 언어에서 같습니다. |
| `--diagnose` | 공급업체 전용 조회를 보내지 않고 인터페이스 사양만 나열합니다. |
| `--standard-only` / `--tray` | 표준 HID와 블루투스 기록만 사용 / 트레이에서 시작합니다. |
| `--licenses` | EXE에 포함된 라이선스를 확인합니다. |

소스 버전은 Tk가 포함된 64비트 Python 3.11~3.14가 필요합니다. `PeriGauge-0.4.0-source.zip` 압축을 풀고 `Start.cmd`를 실행하거나 프로젝트 루트에서 `python -m perigauge --lang ko`를 실행합니다. `python -m pip install ./perigauge-0.4.0-py3-none-any.whl`로 설치한 뒤 `perigauge`를 실행해도 됩니다. 별도의 런타임 패키지는 필요하지 않습니다.

**저장 위치**　설정, 사용자 프로필, 선택 사항인 `history.sqlite`는 `%LOCALAPPDATA%\PeriGauge`에 저장됩니다. 기록에는 해시 처리한 기기 식별자를 사용하며 기기 이름, 블루투스 기록, 원본 보고서는 저장하지 않습니다. 데이터를 자동으로 업로드하거나 프로필을 자동으로 내려받지 않습니다.

**로컬 API**　기본적으로 꺼져 있습니다. **기록 및 알림**에서 **이번에만 켜기**와 **PowerShell 명령 복사**를 차례로 누르고 본인 PC에서 실행하면 `127.0.0.1`에서 최근 읽기 전용 스냅샷을 받을 수 있습니다. 명령에 세션 토큰이 있으므로 공유하지 마세요. API를 끄거나 앱을 종료하면 토큰이 만료됩니다. [API 예시](API.md)

[기여 방법](../CONTRIBUTING.md) · [변경 기록](../CHANGELOG.md) · [출처 및 감사의 글](../NOTICE.md) · [MIT 라이선스](../LICENSE)

PeriGauge는 독립 프로젝트이며 기재된 브랜드와 제휴 관계가 없습니다.

[Code signing policy](../CODE_SIGNING.md) · v0.4.0은 서명되지 않았습니다. 배포 출처와 SHA-256을 확인하세요.
