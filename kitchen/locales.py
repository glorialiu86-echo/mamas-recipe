"""Reading interface. Unknown messages fall back to English."""

LANGUAGES = [
    ("zh-hans", "中文"),
    ("en", "English"),
    ("es", "Español"),
    ("it", "Italiano"),
    ("fr", "Français"),
    ("ja", "日本語"),
    ("pt", "Português"),
    ("de", "Deutsch"),
    ("ko", "한국어"),
]


def labels(rows):
    result = {}
    for row in rows.strip().splitlines():
        en, *values = row.split("|")
        result[en] = dict(zip([lang for lang, _ in LANGUAGES[2:]], values, strict=True))
    return result


READING = labels("""
Our story|Historia|Storia|Notre histoire|想い|História|Über uns|이야기
Our album|Mi álbum|Album|Mon album|家族のアルバム|Meu álbum|Mein Album|우리 앨범
Sign in|Entrar|Accedi|Connexion|ログイン|Entrar|Anmelden|로그인
Sign out|Salir|Esci|Sortir|ログアウト|Sair|Abmelden|로그아웃
＋ Record a dish|＋ Anotar|＋ Annota|＋ Écrire|＋ 料理を記録|＋ Anotar|＋ Festhalten|＋ 기록하기
Visit the family album|Ver el álbum familiar|Sfoglia l’album di famiglia|Ouvrir l’album de famille|家族のアルバムを見る|Ver o álbum da família|Zum Familienalbum|가족 앨범 보기
What we love about our families|Lo que admiramos de nuestra familia|L’orgoglio di famiglia|Ce qui fait notre fierté|うちの家族の自慢|O orgulho da nossa família|Was uns stolz macht|우리 가족 자랑
Family specialties|Especialidades de casa|Specialità di famiglia|Spécialités de famille|わが家の得意料理|Especialidades da família|Familienrezepte|우리 집 대표 요리
Everyone|Todos|Tutti|Tout le monde|みんな|Todos|Alle|모두
From the albums|Álbumes de familia|Album di famiglia|Albums de famille|家族のアルバム|Álbuns de família|Familienalben|가족 앨범
By|De|Di|Par|作った人|Por|Von|만든 사람
Share ↗|Compartir ↗|Condividi ↗|Partager ↗|共有 ↗|Partilhar ↗|Teilen ↗|공유 ↗
Original|Original|Originale|Original|原文|Original|Original|원문
Copy original|Copiar original|Copia originale|Copier l’original|原文をコピー|Copiar original|Original kopieren|원문 복사
Ingredients|Ingredientes|Ingredienti|Ingrédients|材料|Ingredientes|Zutaten|재료
Method|Preparación|Preparazione|Préparation|作り方|Preparo|Zubereitung|만드는 법
Unconfirmed|Sin confirmar|Da verificare|À confirmer|未確認|A confirmar|Unbestätigt|미확인
What to look for|En qué fijarse|A cosa fare attenzione|Les signes à observer|見極めのコツ|O que observar|Worauf achten|확인할 점
Cooking conditions|Condiciones de cocción|Condizioni di cottura|Conditions de cuisson|調理条件|Condições de preparo|Garbedingungen|조리 조건
Yield|Cantidad final|Quantità finale|Quantité obtenue|出来上がりの量|Rendimento|Ergibt|완성량
Substitutions|Alternativas|Sostituzioni|Substitutions|代用できるもの|Substituições|Alternativen|대체 재료
Storage|Conservación|Conservazione|Conservation|保存方法|Conservação|Aufbewahrung|보관
Open questions|Preguntas pendientes|Domande aperte|Questions en suspens|次に聞きたいこと|Perguntas em aberto|Offene Fragen|더 물어볼 것
Letters from other kitchens|Cartas de otras cocinas|Lettere da altre cucine|Courrier des autres cuisines|よその台所からの便り|Cartas de outras cozinhas|Post aus anderen Küchen|다른 주방에서 온 편지
Interview guide|Guía de entrevista|Guida alle domande|Guide d’entretien|聞き方|Guia de entrevista|Fragehilfe|인터뷰 안내
Contribute|Colaborar|Contribuisci|Participer|参加する|Contribuir|Mitmachen|참여
Privacy & terms|Privacidad y uso|Privacy e condizioni|Confidentialité et conditions|プライバシーと規約|Privacidade e termos|Datenschutz und Regeln|개인정보 및 약관
Lunar New Year|Año Nuevo lunar|Capodanno lunare|Nouvel An lunaire|春節|Ano Novo Lunar|Mondneujahr|설날
Home for Lunar New Year · Interview Mum|A casa por el Año Nuevo lunar · Entrevista a mamá|A casa per il Capodanno lunare · Intervista la mamma|En famille pour le Nouvel An lunaire · Interview de maman|春節の帰省に、お母さんをインタビュー|Em casa no Ano Novo Lunar · Entreviste a mãe|Zum Mondneujahr daheim · Interview mit Mama|설날에 집에서 엄마 인터뷰하기
Interview Mum this Lunar New Year|Entrevista a mamá este Año Nuevo lunar|Intervista la mamma per il Capodanno lunare|Interviewe maman pour le Nouvel An lunaire|春節にお母さんをインタビュー|Entreviste a mãe neste Ano Novo Lunar|Interviewe Mama zum Mondneujahr|이번 설날엔 엄마를 인터뷰해요
Mum, I’m working.|Mamá, estoy trabajando.|Mamma, sto lavorando.|Maman, je travaille !|お母さん、遊んでないよ。|Mãe, estou trabalhando.|Mama, ich arbeite.|엄마, 나 노는 거 아니야.
You’re my cover story!|¡Hoy sales en portada!|Sei tu in copertina!|C’est toi qui fais la une !|今日はお母さんが主役！|Você é a capa de hoje!|Du bist meine Titelstory!|오늘의 주인공은 엄마야!
Want a break from chores and a grin from Mum? Hold up your phone like a microphone. “Mum, if the whole world could try just one of your dishes, which one would steal the show?”|¿Quieres descansar de las tareas y hacer sonreír a mamá? Usa el móvil como micrófono. «Mamá, si el mundo pudiera probar un solo plato tuyo, ¿cuál elegirías?»|Vuoi una pausa dalle faccende e un sorriso della mamma? Usa il telefono come microfono. «Mamma, se il mondo potesse assaggiare un solo tuo piatto, quale sceglieresti?»|Envie de souffler un peu et de faire sourire maman ? Tends ton téléphone comme un micro. « Maman, si le monde entier ne pouvait goûter qu’un seul de tes plats, lequel choisirais-tu ? »|家事をちょっと休んで、お母さんを笑わせよう。スマホをマイクにして「お母さん、世界中の人に一品だけ食べてもらうなら、どれにする？」|Quer uma pausa nas tarefas e um sorriso da mãe? Use o celular como microfone. “Mãe, se o mundo pudesse provar só um prato seu, qual seria?”|Lust auf eine Pause vom Abwasch und ein Lächeln von Mama? Nimm dein Handy als Mikro. „Mama, wenn die ganze Welt nur ein Gericht von dir probieren dürfte, welches wäre es?“|집안일도 잠깐 쉬고 엄마도 웃게 해 볼까요? 휴대폰을 마이크처럼 들고 물어보세요. “엄마, 전 세계에 딱 한 가지 요리를 선보인다면 뭘 고를 거야?”
Get my interview prompts|Ver las preguntas|Prendi le domande|Voir les questions|質問メモを見る|Ver perguntas|Zum Spickzettel|인터뷰 질문 보기
Interview prompts|Preguntas|Domande|Questions|質問メモ|Perguntas|Fragen|인터뷰 질문
Pick a fun question|Elige una pregunta|Scegli una domanda|Choisis une question|質問を選ぶ|Escolha uma pergunta|Frage aussuchen|질문 뽑기
Our family cook, front-page news!|¡Nuestra chef en portada!|La nostra chef in prima pagina!|Notre cheffe fait la une !|わが家の料理人が一面に！|Nossa chef na capa!|Unsere Küchenstars auf der Titelseite!|우리 집 요리사가 1면에!
Dinner’s ready!|¡A comer!|A tavola!|À table !|ごはんだよ！|À mesa!|Essen ist fertig!|밥 먹자!
A space for the first family photo.|Un lugar para la primera foto familiar.|Qui ci sarà la prima foto di famiglia.|Une place pour la première photo de famille.|最初の家族写真はここに。|Espaço para a primeira foto de família.|Platz fürs erste Familienfoto.|첫 가족사진을 위한 자리.
No styling needed. Catch the moment someone brings the dish to the table.|No hace falta posar. Basta con ese instante en que el plato llega a la mesa.|Basta una foto di chi porta il piatto in tavola.|Pas besoin de poser. Saisissez l’instant où le plat arrive à table.|料理を食卓に運ぶ瞬間を、そのまま撮ってみよう。|Basta registrar o momento em que o prato chega à mesa.|Fotografiere einfach den Moment, in dem das Essen auf den Tisch kommt.|요리를 식탁에 올리는 순간을 담아 보세요.
Save a private page →|Guardar en privado →|Salva in privato →|Garder en privé →|非公開で保存 →|Guardar em privado →|Privat speichern →|비공개로 저장 →
""")

READING.update(
    labels("""
My signature dish|Mi especialidad|La mia specialità|Ma spécialité|私の得意料理|Minha especialidade|Meine Spezialität|내가 자신 있는 요리
Likes from other families|Me gusta de otras familias|Mi piace da altre famiglie|Mentions J’aime des familles|ほかの家族からのいいね|Curtidas de outras famílias|Gefällt anderen Familien|다른 가족의 좋아요
Times other families said they made it|Veces que otras familias me dijeron que les salió bien|Quante volte altre famiglie mi hanno detto che ci sono riuscite|Réussites racontées par d’autres familles|ほかの家族から届いた「できたよ」の数|Vezes que outras famílias me contaram que conseguiram|So oft haben mir andere Familien geschrieben, dass es geklappt hat|다른 가족이 성공했다고 알려온 횟수
Also on the table in|También ha llegado a las mesas de|In tavola anche qui|À table aussi ici|こんな場所の食卓にも|Também chegou às mesas de|Auch hier auf dem Tisch|이곳 식탁에도 올랐어요
Save picture|Guardar imagen|Salva immagine|Enregistrer l’image|画像を保存|Salvar imagem|Bild speichern|이미지 저장
Share with family|Compartir con la familia|Condividi in famiglia|Partager en famille|家族に送る|Compartilhar com a família|Mit der Familie teilen|가족과 공유
Download picture|Descargar imagen|Scarica immagine|Télécharger l’image|画像をダウンロード|Baixar imagem|Bild herunterladen|이미지 다운로드
Send picture|Enviar imagen|Invia immagine|Envoyer l’image|画像を送る|Enviar imagem|Bild senden|사진 보내기
Press and hold the picture to save it, then share it with family.|Mantén pulsada la imagen para guardarla y compártela con tu familia.|Tieni premuta la foto per salvarla e condividila con la famiglia.|Appuyez longuement sur l’image pour l’enregistrer puis la partager.|画像を長押しして保存し、家族に送ってください。|Pressione a imagem para salvá-la e enviá-la à família.|Bild gedrückt halten, speichern und mit der Familie teilen.|사진을 길게 눌러 저장하고 가족에게 보내세요.
See how to make it|Ver la receta|Guarda la ricetta|Voir la recette|作り方を見る|Ver a receita|Zum Rezept|만드는 법 보기
""")
)
