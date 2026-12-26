#!/usr/bin/env python3
"""한국어 글에서 기계로 찾을 수 있는 것만 찾는다. 파일은 고치지 않는다.

쓰는 법
  check.py 글.md                      대본, SNS 글, 번역문
  check.py 자막.srt [--세로]           자막(.srt, .vtt)
  check.py ko.ts                       화면 코드(.ts .tsx .js .jsx) 속 한글
  check.py ko.json                     화면 문구
  check.py 고친파일 --원본 원래파일     고치다가 깨진 곳이 없는지 보고, 바뀐 곳을 번호로 보여 준다
                                       (자막: 번호·시간·칸 수 / JSON: 키·변수·태그 / 글: 바뀐 줄)

종료 코드: 0 걸린 것 없음, 1 읽어 볼 것 있음, 2 파일 문제나 깨진 곳 있음
"""
import json
import re
import sys
from collections import Counter

HAN = re.compile(r"[가-힣]")
ENDINGS = tuple("다요죠까네니냐자지라나군걸게어아해래데든봐줘돼야마구려오와가고서면며여음함대빠꺼뻐커써켜워렴떠져쳐뭐")
GREET = r"(?<!하루 )(?<!주말 )(?<!밤 )(?<!저녁 )(?<!시간 )(?<!연휴 )(?<!명절 )(?<!새해 )(?<!여행 )(?<!휴가 )(?<!한 해 )"
L = "".join(chr(0xAC00 + 28 * k + 8) for k in range(399) if chr(0xAC00 + 28 * k + 8) != "들")  # ㄹ로 끝나는 글자. "분들께"는 맞는 말이라 뺀다
SI = r"(?:으?세요|으?십니다|으?셨(?:어요|습니다)|으?셔서|으?시고|으?시니|으?시네요)"  # 높이는 말끝
THING = r"(?:커피|음료|음식|메뉴|상품|제품|재고|자리|좌석|객실|사이즈|색상|가격|요금제?|금액|할인|쿠폰|포인트|배송|택배|가방|신발|구두|옷|책|그릇|화장실|주차장|엘리베이터|진동벨|티켓|기능|유효 ?기간|유통 ?기한|영업 ?시간)"
BE = r"(?:저렴하|비싸|싸|크|작|가볍|무거우|튼튼하|예쁘|빠르|느리|따뜻하|맛있|다르|걸리|지나|쌓이|들어가|나오|울리|남|끝나|도착하|열리|닫히|소진되|포함되|마감되|품절되|준비되)"  # 물건에 붙는 풀이말. "내세요"처럼 손님이 할 일은 넣지 않는다
# 아래는 임자말이 사람이 아닌지 보고 고른다. HER는 사람을 가리키는 말, OWN은 사람의 몸이나 마음처럼 함께 높여도 되는 말
HER = re.compile(r"(님|분|분들|어머니|아버지|할머니|할아버지|엄마|아빠|부모|선생|손님|고객|환자|사장|교수|원장|여러분|어르신|부부|이모|삼촌|고모|누구|당신|본인|기사|주인|회원|보호자|가족|학생|선수|직원|배우|강사|의사|간호사|아이|아기)(께서|들)?$")
OWN = re.compile(r"(키|손|발|눈|귀|목|코|입|몸|배|속|살|힘|말|말씀|목소리|마음|얼굴|피부|머리|머릿결|허리|무릎|다리|어깨|팔|이마|체격|체온|혈압|열|성격|인상|걸음|손길|미소|웃음|기억력|연세|나이|춘추|식사|댁|건강|사이|발음|솜씨|시력|청력|덩치|체구|안색|표정|말투|취향|기분|마음씨|손재주|눈썰미|잠|일|퇴근|출근|시간|차례|순서|안목|걱정|고민|부담|기대|관심|정|눈물|웃음소리|통)$")
B = "".join(chr(0xAC01 + 28 * k) + "-" + chr(0xAC1B + 28 * k) for k in range(399))  # 받침이 있는 글자. "책예요"는 "책이에요"가 맞다
SAY = r"(?:시고|시니까?|시네요|시는|시지만|시거든요|십니다|실 예정|시려면|셔서|셔야|시겠[가-힣]+|셨(?!으면)[가-힣]+|신다|신 거|실 거|세요)"
ONLY = r"저렴하|비싸|진하|은은하|뜨거우|낡으|그치|울리|열리|닫히|팔리|스며드|고장 ?나|(?:품절|마감|발송|배송|소진|매진|입고|출고|포함|적용|완료|인상|할인|완성|소독|충전)되"  # 사람에게는 거의 안 쓰는 풀이말
EITHER = r"가벼우|무거우|튼튼하|빠르|느리|따뜻하|맛있으|다르|걸리|지나|쌓이|들어가|나오|나가|남으|끝나|도착하|출발하|준비되|떨어지|가까우|차|크|작으|싸|맵|매우|두꺼우|얇으|부드러우|촉촉하|깊으|들어오|마르|뻑뻑하|순하|젖혀지|켜지|꺼지|벗겨지|찢어지|깨지"
RAISED = re.compile(r"(?<![가-힣])(?:(" + ONLY + r")|(" + EITHER + r"))" + SAY)
PLACED = re.compile(r"(?:주차장|매장|화장실|객실|자리|좌석|재고|사료|소음|번호|정원|기한|메뉴|제품|냄새|털|매트|수수료|[관리배송연회주차수]{2}비)[은는이가] (?:[가-힣0-9]+ ){0,4}(?:있으|없으|많으|적으)(?:십니다|세요|셔서|셨[가-힣]+)(?!\?)|[가-힣]+[은는이가만] (?:[가-힣0-9]+ ){0,3}(?:적혀|놓여|남아|붙어|쌓여|들어가) 계(?:십니다|세요|셔서|셨[가-힣]+)")
BESIDE = re.compile(r"(?<![가-힣])([가-힣]+)[은는] (?:[가-힣0-9]+ ){0,3}(?:층|쪽|옆|앞|뒤|안|끝|위|밑|아래|실|대|기둥|복도|입구|곳)에 (?:있으|놓여 계|붙어 계)(?:십니다|세요)(?!\?)")
COPULA = re.compile(r"(?<![가-힣])(?:[가-힣]*(?:약|정상|착불|선불|무료|유료|품절|별도|휴무|휴일|방학|[월화수목금토일]요일|할인|[0-9십백천만] ?원|개월|상품|제품|메뉴|행사|사이즈|색상|국산|가죽|세트|신상|옵션|자리|좌석|가격|재고|배송|맛)|(?:[0-9]0|[이삼사오]?십) ?분|(?<=[한두세네섯] )시간|마감|(?:할인|세일|행사|점검|공사|수리|조율|판매|품절|예약) 중|(?<=[0-9일이삼사오육칠팔구십] )층|(?:[한두세네섯곱덟홉]|열|[0-9]) ?시|[0-9십백천] ?(?:센티미터|센티|미터|킬로그램|킬로|그램|도|퍼센트|%))이?(?:세요|십니다|셔서|시고|시니까?|시구요)(?!\?)")
STYLE = [
    ("버릇처럼 나오는 말", r"단순(한|히) .{1,24}(아니라|아닌)|[을를] 넘어[, ]|혁신적|패러다임|(새로운|가치의) 지평|자리매김|차원이 다른|무한한 가능성|찬란하게|핵심 동력|세 마리 토끼|여정(을|의|에|은|이|입)(?![가-힣]*[가이] )|놀라운 변화|게임 ?체인저|[을를] 선사(합|할|하)|시간을 가져 ?(보|볼)|(이|다|것이)라고 (할|볼) 수 있(습니다|겠|다)|수 있다고 볼 수 있|좋은 질문입니다|도움이 되셨기를|결국 중요한 것은"),
    ("영어를 옮긴 말일 수 있음", r"당신(은|이|의|을|에게|께)|그것(은|이|을|에게|의) |(에|으로) 의(해|하여)|(으)?로 하여금|[을를] .{0,8}하게 만들었|(?<![가-힣])(나|저|우리|너|사람들)[를을] (?!웃게|울게)[가-힣]+게 만[들든]|의미하는 바|들? 중의? (하나|한 명)(입|이|였|다)|가장 .{1,24} 중의? 하나|에게 있어서?(?= )|(?<![집밖안옆곁앞뒤향원사교실])에 있어서(?!요)|는 데 있어 |에 있어 (큰|매우|가장|중요)|에도 불구하고|(식사|저녁|점심|파티|바비큐|배송|기다림|낮잠|산책|잔|수업|연습|공연|면접|상담|인터뷰)[을를] (가졌|가집니|가질)|(들|어려움|관계|종류의 [가-힣]+)[을를] 가지고 (있(?!는 )|계)|어떤 [가-힣]+도 가지고 있지|의 경험을 가진|(경향|두려움|무게|공간)[을를] (가지고 있|가졌|가진)|(회의|시간|만남|모임|하루|대화|휴식|이해)[을를] .{0,6}(가졌|가집|갖[는고]|가질|가지시|가지세|가지는)|(특징|장점|기능|의미|가치|능력|역사|문제|가능성|목표|필요성|약속|일정)[을를] (가지고 있|가진다|가집니다)|(개|명|마리|가지|대|채)의 (?:[가-힣]+ )?[가-힣]+[을를] (가지고 있|갖고 있|가진 |가졌)|(명|마리|개|권|장)의 (?:[가-힣]+ )?[가-힣]+들(이|은|을|로|의|에|과) |[한두세네] 잔의 (?:[가-힣]+ )?(커피|물|우유|맥주|와인|주스|[가-힣]*차)(?![가-힣]{2})|(?<![가-힣])([한두세네]|다섯|여섯|열|[0-9]+) ?((명|마리|권|장)들|개들(?!이))|(으)?로부터 (빌|받|배|들|걸어|도보|큰|고통)|로부터 .{1,14}(받았|받은|얻었|배웠)|로부터의 |것으로부터|로의 [가-힣]+[은는이가] |에서의 (나|우리)의 |주저하지 말고|(?<![가-힣])나의 [가-힣]+[을를은는이가]? .{0,12}(?<![가-힣])나의 |(?<![가-힣])(그녀|그|그들)의 [가-힣]+(을|를|에게|에) .{0,12}(?<![가-힣])(그녀|그|그들)의 |(할머니|어머니|엄마|언니|누나|이모|고모|딸|아내|여동생|고양이|강아지)[가-힣]* .{0,16}(?<![가-힣])그녀[는가의] |(?<!그의 )(할아버지|아버지|아빠|오빠|삼촌|아들|남편|남동생|고양이|강아지)[은는이가] .{0,16}(?<![가-힣])그의 |[가-힣]+의 [가-힣]+의 [가-힣]+의 |에 대한 [가-힣]+의 [가-힣]+[을를] |나는 믿는다,|아무리 .{0,14}해도 지나치지 않|[을를] 필요로 (하|한|합|했)|될 필요가 있|는 중에 있|(위치해|위치하고|위치되어|존재하고) 있|사실에 대해|잊을 수 없는 추억을 (주|준|줬|줍)|는 것을 (시작|결심|실시|반복|멈추|멈췄|멈춘|멈출|사랑|주저|원[한합해했]|잊지 마|허락하지 마)|는 것은 (매우 |아주 |정말 |굉장히 )?(중요하다|중요합니다|좋은 생각)|가장 사랑하는 것은|는 것에 대해 [가-힣 ]{0,8}(감사|행복|열정|기쁩|기쁘)|는 것 없이 |는 것에 (도전|실패|성공)|(하|되|쓰|만드|보)는 것[이을] 가능(하|합|해|한|했)|가능하게 (합|해|한|했)|[을를] 위해 이용 가능|추천(됩니다|된다|되지 않)|많은 수의 |는 것을 (도와 ?[주준줍줄]|돕|허락하지 않)|에게서 [가-힣 ]{1,10}[을를] 가져갔|오고 있는 중|안전한 여행을 가지|(마리|가지|대)[를을] 가지고 있|[이가] 요구(됩니다|된다)|행해(진|졌|질|지)|도록 (만들었|만든다|만듭니다|이끌)|게 유지시|(결정|실수|차이)[을를] 만(든다|듭|들었|들어 [내냈])|[을를] 더 [가-힣]+게 만(든다|듭니다|들었)|[을를] 더 나은 [가-힣]+로 만|기에 충분히 |놓치기에는? 너무 |자신을 발견(했|하|한)|(내|나의|제) 인생에서 가장|지금까지 [가-힣]+ 본 가장|(것|지|음)[을를] (우리|나|저)에게 (말해|알려) ?(준|줍|주)|왜 .{1,24}지를 설명해|요, 왜냐하면|다, 왜냐하면|얼마나 [가-힣]+ .{0,14}인가!|인내심에 감사|자유롭게 느끼|해 오고 있|않는 중[이입]|그 이하의 |[을를] 야기[하했합한]|그것 (안|위|속|옆)|시도해 볼 가치|있는 어떤 것이(다|었다)|는지에 대한 (정보|안내)[을를] 제공|나쁜 시간을 보|(이해|지식|능력|기술)[을를] 소유|(놀라움|실망)[을를] 느|더 적은 [가-힣]+[을를] |보이게 만들었|(?<![가-힣])더 많은 (?!분|사람)[가-힣]+[은는] |(조언|도움|웃음|즐거움|편안함|선택지|추억)[을를] 제공|많은 (책|물건|영화|음식|사진|선물|가게|문제|질문|의견|노력|기억|가방|옷|나무|꽃|건물|단어|이야기|나라|도시)들"),
    ("겹친 피동", r"되어[지진졌질져집]|(보여|쓰여|잊혀|불려|읽혀|나뉘어|닫혀|덮여|놓여|쌓여|섞여|묶여|담겨|열려|잠겨|찢겨|끊겨|팔려|걸려|적혀|꺾여|뽑혀|막혀|눌려|바뀌어|믿겨|잘려|뜯겨|꽂혀|싸여|매달려|풀려|쫓겨|안겨|씻겨|긁혀|밟혀|뒤집혀|접혀|묻혀|밀려|물려|실려|깔려|뚫려|휩쓸려|잡혀|얹혀|맺혀|박혀|먹혀|베여|파여|꼬여|모여|깎여|엮여|찍혀|빼앗겨|뺏겨|감겨|들려|닦여|쪼여|낚여|떼여|채여|썰려|헐려|털려|쓸려)[지진집졌질져]"),
    ("물건을 높임", r"(커피|음료|주문|음식|메뉴|상품)(이|가|은|는|도)? ?나오셨(습니다|어요)|(?<![님분이가께서] )나오셨(습니다|어요)|품절이(십|세)|(원이|무료|무료이|할인이)(십니다|세요)|[가-힣]실게요|(재고|자리|사이즈|화장실|주차장|상품|제품|메뉴|쿠폰|할인|포인트|가격|색상)(이|가|은|는|도)? .{0,10}((있으|없으)(십니|세요(?!\?))|되셨|되십)|" + THING + r"[은는이가도] (?:[가-힣0-9]+ ){0,3}" + BE + SI + r"|진동벨이 울리시|(가능|불가|완료|포함|적용)(하|되)?(십니다|세요|셨습니다)|" + GREET + r"되세요|되십니다"),
    ("맞춤법", r"몇일|됬|되요|(?<![가-힣])안되(?=[ .!?,]|$)|(?<=[ 안])되(?=[?!.~]|$)|안돼는|돼(는|고|면|기|니)(?![가-힣])|되서(?![가-힣])|되야|됌|됀|않(돼|되)[요는]?(?=[ .!?,]|$)|(?<![가-힣])않(하|했|할|합|해|먹|갔|갈|보|좋)|어떻해|어떻하|(감기|몸살|독감|상처|(?<![가-힣])병(?=[이은도] ))(가|이|는|은|도)? ?.{0,6}(?<![가-힣])낳(으|았|아|기|는)|병이 낳|(?<=감기 )빨리 낳|[" + L + r"]께요?(?=[ .!?,~]|$)|[가-힣]꺼(야|예요|에요)|거에요|아니예요|뵈요|금새|오랫만|설겆이|왠(?!지)|웬지|어의없|(할|볼|될|[가-힣]을)려고|역활|(일일|깨끗|곰곰|틈틈|번번|뚜렷|느긋|버젓)히|몇 일|잠[궈궜]|담[궈궜]|(김치|된장|부대|순두부|청국장)찌게|육계장|떡볶기|희안하|어짜피|가르[키켜]|설레(임|이는|였)|통채로|던지 [가-힣]+던지|갯수|댓가|촛점|(있|없|했|겠|었|았)슴|읍니다|깍[아았고는은을](?!두)|고추가루|(?<!여)기저기|맞[겨겼]|(박스|껍질|뿌리|상자|봉지|냄비|그릇|병)채(?=[ 로])|(점|집|실|관|역|장|가게|마트|카페|은행|병원|학교|회사|식당)에(도|서)? (꼭 |잠깐 |잠시 |한번 )?들려(?=서|야| 보| 주|[.!?])|(택배|우편|소포)로 붙|편지를 붙[였이]|(?<![가-힣])문안(하|해|한)|(훨씬|더|제일|가장|[는은] ?게|[는은] ?것이|[는은] ?편이) 낳|(?<![가-힣])않 [가-힣]|(?<![가-힣])(줄|올|쉴|탈|마실|보낼|버릴|바꿀|고칠)려고|(부장|팀장|과장|사장|대표|상사|실장|본부장)님?(께|에게|한테) .{0,8}결제[를 ]*(받|올)|설레(여|이어)|(?<![을를] )(?<![가-힣])(다|빨리|얼른|거의|싹) 낳(았|으|아|는)|에 (잠깐 |잠시 |꼭 )?들렸다가?(?= (바로|가|오|갈|올|왔|갔))|떼[우운웠울]|(?<!살)(?<!살이 )찌게[를은가의도와]|구렛나루|눈꼽|(?<![가-힣])베게(?![가-힣]{2})|(허리|어깨|가슴|주름|우산)[를을] (?:[가-힣]+게 )?피[고면세자]|(학생|부모|친구|의사|교사|직원|사람|엄마|아빠|선배)으?로써|만듬|힘듬|[가-힣]길 바[래랬램](?!다)|([가-힣]을|할|될|올|갈)런지|오랜동안|어쨋|하마트면|건내[주준줬]|절대절명|홀홀단신|풍지박산|일사분란|환골탈퇴|폭팔|휴계|(까|고마|반가|아름다|가까)와[요서졌]|[" + B + r"]예요|[았었겠]데니까|가능한 (빨리|많이|일찍)|(?<![가-힣])(일부로 (그랬|그런|안|늦|모른|찾아|시간)|(구지|제작년|햇님|인삿말|머릿말|장마비|등교길|하교길|닥달|곱배기|눈쌀|빈털털이) )|뒤쳐[지진졌]|삼가[하해]|치[뤘뤄]|[가-힣](넉|숙|슴|답)치 않|예컨데|단언컨데|(?<![가-힣])미쳐 (몰|못|생각|알)|자리를 빌어|무릎쓰|정답을 맞[추춰췄]"),
    ("딱딱한 말", r"수행하[여였]|수행해 주|이행하[여였]|요구되오니|(?<=[하되이리라])오니(?=[ ,])|필히|소정의|하는 자는|됨에 따라|비정상 ?종료|파라미터|익월|익일|금일(?![가-힣])|금번|귀하|재인증|재시도를|불가합니다|(이|가) 불가(하|합)|시 [가-힣]+이 불가|[을를] 진행(할 예정|하였|하시겠)|(으)?로 인하여|하여 주시기|하였습니다|양지하|숙지하|내방하|엄금|(협조|주의|참고|유의|확인|참석|제출|조치) 바(람|랍니다)|상기 (사항|내용|기간|금액|장소)|(적발|위반|위반할|미납|미해지) 시(?= )|(?<![가-힣])기 (제출|납부|신청)|아니함|(중지|부과|실시|제한|금지|불허)함|지참하(여|시)|구비 ?서류|납부하(여|시)|의거하|에 한(하여|함)|협소|(점검|공사|내부 사정) 관계로|[함음]을 (알려|공고|고지|통보)|[을를] 요(합|함|한다)|상이(하|함|한|할)|요망|지양하|권고(드|하오)|통지(합|할|함|드)|조속한 시일|수령하(여|시)|(동|하)절기|(?<![가-힣])하기 (서류|사항|내용|일정)|(하|되)여 (주실|주십|야 [한합함])|(?<![가-힣])당(사|점)[는은가의에로 ]|(?<![가-힣])당 (세대|매장|미용실|병원|시설|업체|아파트|이발소|치과|학원|호텔|식당|카페|센터|기관|도서관|농장|극장|은행|점포)|(?:^|[.,] )본 (물품|제품|상품|매장|시설|행사|공사|안내|수영장|병원|도서관|아파트)|(?<![가-힣])전일 [0-9]|미(지참|도착|착용|반납|납부|제출|참석|준수|수령|신청|이행)|(?<![가-힣])(금주 (중|내|안|[월화수목금])|익주|조속히)|금일부|(?<!와)[는인된]바(?=[ ,])|(는|한|된) 바(입니|이[며다오])|고지(함|합니다|드립|할 예정|하오)|통보(합|할| ?예정|함|하오)|조치(하여|하시기|할 예정|함)|이관(되|하|될)|간주(하|함|합|됨|됩)|시정[을를]? ?(요|하)|(시행|개최|발생|실시)에 (따른|따라|대하여)|이전에 따른 (소음|안내|불편|휴)|[하시]기 바람(?=\W*$)|집결하|유념하|하시어|순연|유선(상|으)로|(?<![가-힣])(고지|통보|요|금|간주)함(?=\W*$)|예정임(?=\W*$)|(할|될|있을|없을|원할|않을) 시(?=,? )|[을를] 희망하(는|시는) |(작성|제출|준수|지참)할 것(?=\.|$)"),
    ("무엇을 가리키는지 확인", r"이런 것들|그런 것들|(그|이|해당) 부분|해당 (내용|작업|요청|사항|건)|그쪽 기준"),
    ("긴 줄표", r"—"),
]
STYLE = [(name, re.compile(rx)) for name, rx in STYLE]
DEV = re.compile(r"존재하지 않|존재합니다|처리 ?중|유효하지 않|입력값|데이터가 없|발생(하였|했)습니다|로딩 ?중|리다이렉트|세션|토큰|플로우")
HOLD = re.compile(r"\{\{.*?\}\}|\$\{[^}]*\}|\$t\([^)]*\)|\{\s*[A-Za-z0-9_.]*\s*\}|(?<![\w:]):[A-Za-z_][A-Za-z0-9_]*(?![\w:])|%(?:\d+\$)?[sdf@]|</?[A-Za-z][^>]*>|\\n|\n")
ICU = re.compile(r"\{\s*\w+\s*,\s*(plural|select|selectordinal)\s*,")
BRANCH = re.compile(r"(=\d+|[A-Za-z_]\w*)\s*\{")
JOSA = re.compile(r"[을은이와]\([를는가과]\)|[를는가과]\([을은이와]\)|\(으\)로|\(이\)")
ENGLISH = re.compile(r"\b(Submit|Cancel|Settings|Save|Delete|Error|Loading|Confirm|Next(?!\.)|Back|Close|Search|Edit|Upload|Download|Please|Sign ?(?:in|up|out)|Log ?(?:in|out)|Try again|Password|Retry)\b")
BUTTON = re.compile(r"(^|[_a-z])(button|btn|cta|submit)$|(^|\.)(buttons|actions|btns)\.[^.]+$|(^|\.)(button|btn|cta)", re.I)


def tail(text):
    return re.sub(r"\W+$", "", text)


def tone(text):
    text = re.sub(r"[\"“][^\"“”]*[\"”]", "", text)  # 따옴표 안은 다른 사람이 한 말이다
    if re.search(r"요\W*\?\W*$", text):  # 묻는 말은 "~합니다" 글에도 섞인다
        return ""
    t = tail(text)
    if re.search(r"(세요|죠|까요|거든요|데요|니까요|고요|네요)$", t):  # "~합니다" 글에도 자연스럽게 섞이는 말
        return ""
    if re.search(r"(니다|니까|십시오)$", t):
        return "합니다"
    if t.endswith("요"):
        return "해요"
    return "한다" if t.endswith("다") else ""


def raised(text):
    """물건이나 일을 높인 말. 풀이말 앞에서 가장 가까운 임자말을 보고, 사람이나 사람의 몸, 마음이면 넘어간다."""
    text = re.sub(r"[가-힣]*(님|분|손님) ?(댁|의) ", "", re.sub(r"[가-힣]+(님|분|손님), ", "", text))
    found = [m.group(0) for m in COPULA.finditer(text)]
    if not re.search(r"께서|께선", text):
        found += [m.group(0) for m in PLACED.finditer(text) if not any(HER.search(w) for w in re.findall(r"([가-힣]+)(?:은|는|이|가|도)(?= )", text[:m.end()]))]
        found += [m.group(0) for m in BESIDE.finditer(text) if not HER.search(m.group(1))]
        for m in RAISED.finditer(text):
            near = re.split(r"[,.?!]|(?:고|(?<!에)서|면|데|니) ", text[:m.start()])[-1].split()
            who = next((w[:-1] for w in reversed(near) if len(w) > 1 and w[-1] in "은는이가도" and w != "정도"), "")
            if HER.search(who) or OWN.search(who) or not (who or m.group(1)) or any(HER.search(re.sub(r"(께서는|에게|께서|은|는|이|가|도|을|를|의|께)$", "", w)) for w in near if w[-1] in "은는이가도을를의께서게"):
                continue
            if m.group(2) and m.group(0).endswith("시네요"):
                continue  # "차가 크시네요"처럼 그 사람의 것을 칭찬하는 말
            if m.group(0).endswith("세요") and re.match(r"들어가|들어오|나오|나가|지나|출발하|도착하|떨어지|꺼지|남으|차|싸", m.group(0)):
                continue  # "이쪽으로 나오세요"처럼 부탁하는 말
            if m.group(1) or not text[m.end():].startswith("?"):
                found.append((who + " " if who else "") + m.group(0))
    return found


def style(where, text, out):
    for name, rx in STYLE:
        for hit in dict.fromkeys(m.group(0).strip() for m in rx.finditer(text)):
            out.append((where, f'{name} "{hit}"', text))
    if not any(w == where and t == text and why.startswith("물건을 높임") for w, why, t in out):
        for hit in dict.fromkeys(raised(text)):
            out.append((where, f'물건을 높임 "{hit}"', text))


def casual(s):
    """'~했음', '퇴근함', '하시길'처럼 SNS에서 일부러 줄여 맺는 말끝"""
    return (ord(s[-1]) - 0xAC00) % 28 in (10, 16) or s.endswith("길")


def sentence(where, text, out, cut=True):
    s = tail(text)
    if not HAN.search(s):
        return
    # 짧은 줄은 제목이나 혼잣말일 수 있다. 길게 설명하다 마침표를 찍고 끊은 줄만 짚는다.
    if cut and len(s) >= 25 and re.search(r"(?<![.])[.][^\w.]*$", text.strip()) and re.search(r"[가-힣]$", s) and not s.endswith(ENDINGS) and not casual(s):
        out.append((where, "설명하다 말고 끊김", text))
    style(where, text, out)
    if len(s) > 90:
        out.append((where, f"한숨에 읽기 김({len(s)}자)", text))


def mixed(tones, out):
    c = Counter(t for t in tones if t)
    if c["해요"] and c["합니다"] and min(c["해요"], c["합니다"]) * 10 >= sum(c.values()):
        out.append(("전체", f"말끝이 섞임(해요 {c['해요']}줄, 합니다 {c['합니다']}줄)", "대본이면 섞여도 괜찮습니다. 공지나 SNS 글이면 하나로 맞추세요"))


def check_text(raw):
    out, tones, code = [], [], False
    rows = raw.split("\n")
    first = 0
    if rows[0].strip() == "---" and "---" in [r.strip() for r in rows[1:]]:
        first = [r.strip() for r in rows].index("---", 1) + 1  # 머리말은 건너뛴다
    for n, line in enumerate(rows, 1):
        s = re.sub(r"^(>\s*)+", "", line.strip())
        if s.startswith(("```", "~~~")):
            code = not code
            continue
        if n <= first or code or not s or re.match(r"(#|\||---|<!--|\[|https?:)", s):
            continue
        item = re.match(r"([-*+]|\d+[.)]) +", s)
        s = s[item.end():] if item else s
        s = s.rsplit("→", 1)[-1].strip()  # "전 → 후"로 적은 줄은 고친 쪽만 본다
        # 긴 줄이 마침표 없이 끝나고 다음 줄이 이어지면 줄만 바꾼 글로 본다
        wrapped = len(s) >= 35 and not re.search(r"[.?!…]\W*$", s) and n < len(rows) and bool(rows[n].strip())
        parts = re.split(r"(?<=[.?!])\s+", s)
        for k, part in enumerate(parts):
            last = wrapped and k == len(parts) - 1
            sentence(f"{n}줄", part, out, cut=not item and not last)
            tones.append("" if last else tone(part))
    mixed(tones, out)
    return out


def seconds(stamp):
    p = [float(x) for x in stamp.strip().replace(",", ".").split(":")]
    return sum(x * 60 ** i for i, x in enumerate(reversed(p)))


def check_subtitle(raw, tall):
    out, tones, buf, start, before, ended, ids = [], [], "", None, "", 0, set()
    for block in re.split(r"\n\s*\n", raw.strip()):
        rows = block.split("\n")
        at = next((i for i, r in enumerate(rows) if "-->" in r), None)
        if at is None:
            continue
        where = rows[at].split("-->")[0].strip()
        if at and rows[at - 1].strip().isdigit():
            where = rows[at - 1].strip() + "번 칸"
        try:
            a, b = (seconds(x.split()[0]) for x in rows[at].split("-->"))
        except (ValueError, IndexError):
            out.append((where or "?", "시간을 읽을 수 없음", rows[at]))
            continue
        if at and rows[at - 1].strip().isdigit():
            if rows[at - 1].strip() in ids:
                out.append((where, "같은 번호가 또 나옴", rows[at - 1].strip()))
            ids.add(rows[at - 1].strip())
        if a < ended - 0.001:
            out.append((where, "앞 자막과 시간이 겹침", rows[at]))
        ended = max(ended, b)
        body = [re.sub(r"<[^>]+>|\{\\[^}]*\}", "", r).strip() for r in rows[at + 1:] if r.strip() and not r.startswith("```")]
        text = " ".join(body)
        if b <= a:
            out.append((where, "끝나는 시간이 시작보다 빠름", text))
        if not HAN.search(text):
            continue
        chars = len(re.sub(r"\s", "", text))
        if len(body) > 2:
            out.append((where, f"{len(body)}줄짜리 자막", text))
        if tall and len(text) > 26:
            out.append((where, f"세로 화면에 김({len(text)}자)", text))
        if not tall and any(len(r) > 24 for r in body):
            out.append((where, f"한 줄이 김({max(map(len, body))}자)", text))
        if b > a and chars / (b - a) > 12:
            out.append((where, f"읽기 빠름(1초에 {chars / (b - a):.0f}자)", text))
        for left, right in zip([before] + body, body):
            if re.search(r"[가-힣]$", left) and re.match(r"(을|를|는|에|의|로|으로|에서|에게|까지|부터)\s", right + " "):
                out.append((where, "조사가 앞말에서 떨어짐", f"{left} / {right}"))
        before = body[-1]
        style(where, text, out)
        tones.append(tone(text))
        start = start or where
        buf = f"{buf} {text}".strip()
        if re.search(r"[.?!…]\W*$", text):
            if len(buf) > 80:
                out.append((start, f"한숨에 읽기 김({len(buf)}자)", buf))
            buf, start = "", None
    mixed(tones, out)
    return out


def cues(raw):
    """자막을 (번호, 시간 줄, 글) 칸으로 나눈다."""
    found = []
    for block in re.split(r"\n\s*\n", raw.strip()):
        rows = block.split("\n")
        at = next((i for i, r in enumerate(rows) if "-->" in r), None)
        if at is not None:
            found.append((rows[at - 1].strip() if at else "", rows[at].strip(), "\n".join(r.rstrip() for r in rows[at + 1:]).strip()))
    return found


def span(stamp):
    a, b = (seconds(x.split()[0]) for x in stamp.split("-->"))
    return a, b


def compare_subtitle(new, old):
    """고친 자막이 원래 자막의 번호와 시간을 지켰는지 본다. (깨진 곳, 바뀐 곳)

    긴 칸을 원래 시작과 끝 시간 안에서 나눈 것은 깨진 것으로 치지 않고 바뀐 곳에 '나눔'으로 적는다.
    """
    a, b = cues(old), cues(new)
    broken, changed, j = [], [], 0
    for i, x in enumerate(a, 1):
        where = f"{x[0]}번 칸" if x[0] else f"{i}번째 칸"
        if j >= len(b):
            broken.append((where, "칸이 사라짐", x[2]))
            continue
        y = b[j]
        if re.sub(r"\s+", " ", x[1]) == re.sub(r"\s+", " ", y[1]):
            if x[2] != y[2]:
                changed.append((where, x[2], y[2]))
            j += 1
            continue
        try:
            (xs, xe), (ys, ye) = span(x[1]), span(y[1])
            parts, end, k = [y], ye, j
            fits = abs(ys - xs) < 0.002 and ye < xe
            while fits and abs(end - xe) >= 0.002:
                k += 1
                if k >= len(b):
                    fits = False
                    break
                s, e = span(b[k][1])
                fits = s >= end - 0.002 and e <= xe + 0.002
                parts.append(b[k])
                end = e
        except (ValueError, IndexError):
            fits = False
        if fits:
            changed.append((where, x[2], f"({len(parts)}칸으로 나눔) " + " | ".join(p[2] for p in parts)))
            j = k + 1
        else:
            broken.append((where, "시간이 달라짐", f"{x[1]} → {y[1]}"))
            if x[2] != y[2]:
                changed.append((where, x[2], y[2]))
            j += 1
    if j < len(b):
        broken.append(("전체", f"없던 칸이 {len(b) - j}개 생김", b[j][2]))
    was, now = [x[0] for x in a], [y[0] for y in b]
    if len(a) == len(b):
        for x, y in zip(was, now):
            if x != y:
                broken.append((x or "?", "번호가 달라짐", f"{x} → {y}"))
    elif all(n.isdigit() for n in was) and now != [str(int(was[0]) + n) for n in range(len(now))]:
        broken.append(("전체", "칸을 나눈 뒤 번호가 차례대로가 아님", " ".join(now[:12])))
    return broken, changed


def has_cue(raw):
    return any("-->" in r for r in raw.split("\n"))


def compare_text(new, old):
    """줄글에서 바뀐 줄을 짝지어 돌려준다."""
    import difflib
    a, b = old.split("\n"), new.split("\n")
    changed = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag != "equal":
            before, after = "\n".join(a[i1:i2]).strip(), "\n".join(b[j1:j2]).strip()
            if before != after:
                changed.append((f"{i1 + 1}줄", before, after))
    return changed


def flat(node, path=()):
    if isinstance(node, (dict, list)) and not node and path:
        yield path, node  # 빈 묶음도 사라지면 알린다
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from flat(v, path + (str(k),))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from flat(v, path + (i,))
    else:
        yield path, node


def name(path):
    return "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in path).lstrip(".")


def ui_line(where, value, out):
    if ENGLISH.search(HOLD.sub(" ", BRANCH.sub(" ", value) if ICU.search(value) else value)):
        out.append((where, "영어가 남아 있음", value))
    if not HAN.search(value):
        return
    style(where, value, out)
    m = DEV.search(value)
    if m:
        out.append((where, f'만드는 쪽에서 쓰는 말 "{m.group(0)}"', value))
    if JOSA.search(value):
        out.append((where, "조사를 괄호로 적음", value))


def holds(text):
    """번역해도 그대로 있어야 하는 것들: 변수, 태그, 줄바꿈, ICU 갈래와 #"""
    found = Counter()
    if ICU.search(text):
        found.update(m.group(1) + "{" for m in BRANCH.finditer(text))
        found["#"] = text.count("#")
        text = BRANCH.sub(" ", text)
    found.update(re.sub(r"\s+", "", h) or "\n" for h in HOLD.findall(text))
    return +found


def changed_ui(new, old):
    after = dict(flat(new))
    return [(name(p), a, after[p]) for p, a in flat(old) if isinstance(a, str) and isinstance(after.get(p), str) and after[p] != a]


def check_ui(new, old=None):
    out, tones = [], []
    items = dict(flat(new))
    for path, value in items.items():
        if not isinstance(value, str):
            continue
        ui_line(name(path), value, out)
        if HAN.search(value):
            if BUTTON.search(name(path)) and len(HOLD.sub("", value)) > 10:
                out.append((name(path), f"버튼 글이 김({len(HOLD.sub('', value))}자)", value))
            tones.append(tone(value))
    mixed(tones, out)
    return out + (broken_ui(new, old) if old is not None else [])


def broken_ui(new, old):
    """고치다가 키, 변수, 태그, ICU 틀이 깨진 곳"""
    out, items, before = [], dict(flat(new)), dict(flat(old))
    for path, a in before.items():
        if path not in items:
            out.append((name(path), "키가 사라짐", str(a)))
            continue
        b = items[path]
        if type(a) is not type(b) or (not isinstance(a, str) and a != b):
            out.append((name(path), "글이 아닌 값이 바뀜", f"{a} → {b}"))
        elif isinstance(a, str):
            if bool(ICU.search(a)) != bool(ICU.search(b)):
                out.append((name(path), "ICU 틀이 깨짐", f"{a} → {b}"))
            elif holds(a) != holds(b):
                out.append((name(path), "변수나 태그가 달라짐", f"{a} → {b}"))
    for path in items:
        if path not in before:
            out.append((name(path), "없던 키가 생김", str(items[path])))
    return out


def check_code(raw):
    out, tones = [], []
    for n, line in enumerate(raw.split("\n"), 1):
        if line.strip().startswith(("//", "*", "/*")):
            continue
        for m in re.finditer(r"""(["'`])((?:\\.|(?!\1).)*)\1""", line):
            if HAN.search(m.group(2)):
                ui_line(f"{n}줄", m.group(2), out)
                tones.append(tone(m.group(2)))
    mixed(tones, out)
    return out


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return f.read().replace("\r\n", "\n").replace("\r", "\n")


def main(argv):
    for s in (sys.stdout, sys.stderr):  # 윈도우처럼 UTF-8이 아닌 창에서도 죽지 않게 한다
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    if any(a in ("-h", "--help", "--도움말") for a in argv) or not argv:
        print(__doc__.strip())
        return 0 if argv else 2
    old, tall, files, i = None, False, [], 0
    while i < len(argv):
        a = argv[i]
        if a in ("--원본", "--original"):
            i += 1
            if i >= len(argv):
                print("--원본 뒤에 파일을 적어 주세요.")
                return 2
            old = argv[i]
        elif a in ("--세로", "--vertical"):
            tall = True
        elif a.startswith("--"):
            print(f"모르는 옵션입니다: {a}")
            return 2
        else:
            files.append(a)
        i += 1
    if not files:
        print("볼 파일을 적어 주세요.")
        return 2
    if old and len(files) != 1:
        print("--원본은 파일 하나와 함께 써 주세요.")
        return 2
    total = bad = unread = 0
    for path in files:
        broken, changed, at = [], None, path  # at: 지금 읽는 파일. 오류를 낼 때 이름을 바로 적는다
        try:
            raw = load(path)
            at = old or path
            before = load(old) if old else None
            for at, body in ((path, raw), (old, before)):
                if body is None:
                    continue
                if not body.strip():
                    print(f"{at}: 빈 파일입니다.")
                    return 2
                if path.lower().endswith((".srt", ".vtt")) and not has_cue(body):
                    print(f"{at}: 자막 칸을 찾지 못했습니다. 시간 줄(00:00:01,000 --> 00:00:03,000)이 있는지 봐 주세요.")
                    return 2
            at = path
            if path.lower().endswith((".srt", ".vtt")):
                out = check_subtitle(raw, tall)
                if old:
                    broken, changed = compare_subtitle(raw, before)
            elif path.lower().endswith((".ts", ".tsx", ".js", ".jsx")):
                out = check_code(raw)
                if old:
                    changed = compare_text(raw, before)
            elif path.lower().endswith(".json"):
                new = json.loads(raw)
                out = check_ui(new)
                if old:
                    at = old
                    was = json.loads(before)
                    broken, changed = broken_ui(new, was), changed_ui(new, was)
            else:
                out = check_text(raw)
                if old:
                    changed = compare_text(raw, before)
        except UnicodeDecodeError:
            print(f"{at}: 글자를 읽지 못했습니다. UTF-8로 저장해 주세요.")
            return 2
        except json.JSONDecodeError as e:
            print(f"{at}: JSON 모양이 아닙니다. {e.lineno}줄을 봐 주세요.")
            return 2
        except OSError as e:
            print(f"{at}: 파일을 열지 못했습니다. {e.strerror}")
            return 2
        if old:
            bad += len(broken)
            print(f"{path}: 깨진 곳 {len(broken)}군데")
            for where, why, text in broken:
                print(f"  [{where}] {why}\n      {one(text)}")
            flat = lambda t: re.sub(r"\s+", "", t)
            wrapped = [c for c in changed if flat(c[1]) == flat(c[2])]
            changed = [c for c in changed if flat(c[1]) != flat(c[2])]
            print(f"{path}: 바뀐 곳 {len(changed)}군데")
            for n, (where, a, b) in enumerate(changed, 1):
                print(f"  {n}. [{where}] {one(a)}\n      → {one(b)}")
            if wrapped:
                print(f"{path}: 줄바꿈과 띄어쓰기만 바뀐 곳 {len(wrapped)}군데\n  " + ", ".join(w for w, _, _ in wrapped))
        note = [x for x in out if x[1].startswith("말끝이 섞임")]
        out = [x for x in out if x not in note]
        total += len(out)
        unread += sum(why.startswith("시간을 읽을 수 없음") for _, why, _ in out)
        print(f"{path}: 읽어 볼 곳 {len(out)}군데")
        for where, why, text in out:
            print(f"  [{where}] {why}\n      {one(text)}")
        for _, why, text in note:  # 대본에서는 섞는 편이 자연스러워서 걸린 곳으로 세지 않는다
            print(f"{path}: 참고. {why}\n      {text}")
    return 2 if bad or unread else 1 if total else 0


def one(text):
    return text.replace("\n", " / ")[:160]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
