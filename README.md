# 마리오 테니스 GC GameCube 한글패치

GameCube 일본판 **마리오 테니스 GC(マリオテニスGC, GOMJ01)**용 비공식 한국어 패치입니다. 일본어로 나오던 게임 안 문장과 그림 글자를 한국어로 바꿨습니다.

- **문장:** 실행 파일(main.dol)의 메뉴 설명, 안내문, 메모리 카드·컨트롤러 메시지, 경기 중 문구 등 메시지 319개를 모두 직접 번역했습니다.
- **글꼴:** 게임 24x24 글꼴의 일본어 글리프 자리와 남는 영역에 번역에 쓰인 한글 438자를 넣었습니다(나눔스퀘어네오).
- **그림 글자:** 메뉴, 모드, 코트, 캐릭터 이름, 컵, 옵션, 일시정지 메뉴, 시합 결과 등 약 280장. 텍스처 3,805장을 전수 검사했고, 원본 글자 영역을 측정해 같은 위치·높이·색으로 다시 그렸습니다.
- **설명 이미지:** 스페셜 게임 규칙 설명 21장, 조작 방법 3장, 키노피오 말풍선 2장의 일본어를 지우고 한국어로 다시 그렸습니다.
- **로고:** 타이틀 로고는 원본(가타카나 포함)을 그대로 두고, 아래 빈 공간에 작은 한국어 부제 "마리오 테니스 GC"를 넣었습니다.

현재 배포판은 **v1.1 (2026-12-11)**입니다.

[패치 다운로드](https://github.com/snake759494/mario-tennis-gc-korean-patch/releases/latest) · [기술 설명](docs/TECHNICAL.md) · [재빌드](docs/BUILD.md) · [변경 기록](CHANGELOG.md) · [권리 안내](RIGHTS.md)

![타이틀 화면](docs/images/01_title.png)

릴리즈에 첨부한 파일은 한글패치 **MarioTennisGC_KR_v1.1.xdelta** 하나입니다.

저장소에는 제작 소스와 한국어 번역만 공개합니다. 다음 파일은 넣지 않았습니다.
- 원본 디스크 이미지와 패치를 적용한 디스크 이미지
- 게임에서 추출한 파일
- 일본어 원문
- 글꼴 파일과 외부 실행 파일

GitHub가 자동으로 만드는 Source code ZIP/TAR는 저장소 소스를 압축한 것이며, 게임 파일이 아닙니다.

## 게임 소개 및 대상 버전

『마리오 테니스 GC』는 카멜롯이 개발하고 닌텐도가 2004년에 발매한 GameCube용 테니스 게임입니다. 마리오와 친구들이 피치 돔을 비롯한 여러 코트에서 싱글스·더블스 경기를 펼칩니다. 캐릭터마다 공격형·수비형 스페셜 샷이 있고, 아이템 배틀·링 샷 같은 변형 규칙과 페인트 테니스 등 스페셜 게임도 들어 있습니다. 북미·유럽에서는 『Mario Power Tennis』라는 이름으로 나왔습니다.

이 패치는 **일본판 GOMJ01 (Rev 1)**에만 적용됩니다. 파일 이름보다 아래 표의 크기와 해시가 맞는지가 중요합니다.

## 적용할 원본

| 항목 | 값 |
| --- | --- |
| 게임 ID | GOMJ01 (Rev 1) |
| 원본 형식 | 수정되지 않은 일본판 GameCube 디스크 ISO (1,459,978,240 바이트) |
| **원본 ISO MD5** | `60a52be1d4d5fadc3838d73d6de200f5` |
| (참고) RVZ로 받은 경우 RVZ MD5 | `e817191ae0b84cf78b5e629f227125be` |
| xdelta 파일 크기 | 4,470,511 바이트 |
| xdelta SHA-256 | `294c3e59db49abc4eb7c4ad5acf416179884fb164f9fef44e01b26c6c0b05a38` |
| 적용 결과 ISO 크기 | 1,459,978,240 바이트 |
| 적용 결과 ISO MD5 | `14aa2cd18e4db147b112eda5b65fbd48` |
| 적용 결과 ISO SHA-1 | `39d8fc918709e4f73edf0239202d5606d42de437` |
| 적용 결과 ISO SHA-256 | `a54a5efdfb6923eff26542a114292a7cb465217cd1b860d60ba3c93dec00386f` |

원본 게임 파일은 사용자가 직접 준비해야 합니다.

## 패치 적용 방법

### 1. RVZ·GCZ·CISO를 ISO로 바꾸기

xdelta는 **압축하지 않은 ISO**에만 적용됩니다. 원본이 RVZ 등 압축 형식이면 먼저 Dolphin에서 ISO로 바꿉니다.

1. Dolphin 게임 목록에서 게임을 우클릭하고 **파일 변환**을 고릅니다.
2. 형식을 **ISO**로 정하고 변환합니다. 이때 "쓰레기 데이터 제거"는 끄세요. 켜면 해시가 달라집니다.

```powershell
.\DolphinTool.exe convert -i '.\Mario Tennis GC (Japan) (Rev 1).rvz' -o '.\Mario Tennis GC (Japan) (Rev 1).iso' -f iso
```

### 2. 해시 확인

```powershell
Get-FileHash -Algorithm MD5 -LiteralPath '.\Mario Tennis GC (Japan) (Rev 1).iso'
```

위 표와 다르면 적용을 중단하세요.

### 3. xdelta UI로 적용

1. 릴리즈에서 `MarioTennisGC_KR_v1.1.xdelta`를 받습니다.
2. xdelta3 패치를 지원하는 도구에서 **Apply Patch** 기능을 엽니다.
3. **Patch**에는 xdelta 파일을, **Source File**에는 해시가 일치하는 원본 `.iso`를 선택합니다.
4. **Output File**에는 새 파일 이름을 지정합니다(예: `Mario Tennis GC (Japan) (Rev 1) (Korean).iso`).

xdelta는 호환성을 위해 압축 없이 만들었습니다. xdelta 자체는 [공식 프로젝트](https://github.com/jmacd/xdelta)를 참고하세요.

### 명령줄로 적용

```powershell
.\xdelta3.exe -d -s '.\Mario Tennis GC (Japan) (Rev 1).iso' '.\MarioTennisGC_KR_v1.1.xdelta' '.\Mario Tennis GC (Japan) (Rev 1) (Korean).iso'
```

### 4. 게임 실행

Dolphin에서 바로 실행하면 됩니다.

## 스크린샷

| | |
| --- | --- |
| ![타이틀](docs/images/01_title.png) | ![메인 메뉴](docs/images/02_menu.png) |
| ![캐릭터 선택](docs/images/03_char.png) | ![플레이 모드](docs/images/04_option.png) |
| ![스페셜 게임](docs/images/05_special.png) | ![일시정지 메뉴](docs/images/06_pause.png) |
| ![규칙 설명](docs/images/07_rules.png) | ![조작 방법](docs/images/08_controls.png) |

## 번역하지 않은 부분

- 음성
- 로고 이미지 속 가타카나(아래에 한국어 부제만 추가)
- 원래 영어로 된 표기: 화면 제목 영문(Main Menu 등, 옆의 일본어 부제는 한글화), "1st Serve"·"Game"·"Replay" 같은 경기 연출 문구, 스태프 롤
- 경기장 안 장식용 깨알 글씨
- 오프닝 동영상에는 글자나 대사 자막이 없어 그대로 두었습니다.

## 알려진 한계

- Dolphin에서 타이틀, 메인 메뉴, 엑시비션(캐릭터·코트·모드·옵션 선택, 경기, 시합 결과), 토너먼트(대회 선택, 경기, 결과, 대진표), 스페셜 게임 페인트 테니스(일시정지 메뉴, 규칙, 조작 방법)를 확인했습니다.
- 처음부터 잠겨 있는 나머지 스페셜 게임 6종과 해금 요소는 게임 안에서 직접 보지 못했습니다. 해당 규칙 이미지와 이름은 텍스처 단위로 번역·확인했습니다.
- 조작 방법 화면은 말풍선 밖으로 나와 있던 원본 글자를 지운 자리에 번진 흔적이 약간 남아 있습니다.
- 실기 GameCube에서의 동작은 확인하지 못했습니다.

진행이 멈추거나 글자가 깨지는 곳이 있으면 이슈로 알려 주세요. 스크린샷과 장소를 함께 올려 주시면 빨리 고칠 수 있습니다.

## 재빌드

[docs/BUILD.md](docs/BUILD.md)를 참고하세요.
