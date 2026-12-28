"""Reading interface. Unknown messages fall back to English."""

from .archive_labels import LABELS as ARCHIVE_LABELS
from .delete_labels import LABELS as DELETE_LABELS
from .editor_labels import LABELS as EDITOR_LABELS
from .error_labels import LABELS as ERROR_LABELS
from .interface_labels import LABELS as INTERFACE_LABELS
from .interface_labels import MANUAL_INGREDIENTS
from .reader_labels import LABELS as READER_LABELS
from .return_labels import LABELS as RETURN_LABELS
from .story_labels import LABELS as STORY_LABELS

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
Public|Público|Pubblico|Public|公開|Público|Öffentlich|공개
Publish this memory|Publicar este recuerdo|Pubblica questo ricordo|Publier ce souvenir|この思い出を公開|Publicar esta lembrança|Diese Erinnerung veröffentlichen|이 추억 공개
Publish recipe|Publicar receta|Pubblica ricetta|Publier la recette|レシピを公開|Publicar receita|Rezept veröffentlichen|레시피 공개
Publish new stories and photos|Publicar nuevos relatos y fotos|Pubblica nuove storie e foto|Publier les nouveaux récits et photos|新しい話と写真を公開|Publicar novas histórias e fotos|Neue Geschichten und Fotos veröffentlichen|새 이야기와 사진 공개
Saved privately. To publish, add|Guardado en privado. Para publicar, añade|Salvato in privato. Per pubblicare aggiungi|Enregistré en privé. Pour publier, ajoutez|非公開で保存しました。公開に必要な項目|Salvo em privado. Para publicar, adicione|Privat gespeichert. Zum Veröffentlichen ergänzen|비공개로 저장했어요. 공개에 필요한 항목
Save a new version. The previous version stays intact.|Guarda una nueva versión. La anterior se conserva.|Salva una nuova versione. La precedente resta invariata.|Enregistrez une nouvelle version. La précédente reste intacte.|前の版を残して新しい版を保存します。|Salve uma nova versão. A anterior fica intacta.|Neue Version speichern. Die vorherige bleibt erhalten.|기존 버전을 유지하고 새 버전으로 저장해요.
Recipe saved privately|Receta privada|Ricetta salvata in privato|Recette enregistrée en privé|レシピは非公開で保存しました|Receita salva em privado|Rezept privat gespeichert|레시피를 비공개로 저장했어요
New memories are public|Nuevos recuerdos públicos|Nuovi ricordi pubblici|Nouveaux souvenirs publics|新しい思い出は公開中です|Novas lembranças públicas|Neue Erinnerungen sind öffentlich|새 추억을 공개했어요
New memories are private|Nuevos recuerdos privados|Nuovi ricordi privati|Nouveaux souvenirs privés|新しい思い出は非公開です|Novas lembranças privadas|Neue Erinnerungen sind privat|새 추억은 비공개예요
Some new memories are private|Algunos recuerdos nuevos son privados|Alcuni nuovi ricordi sono privati|Certains nouveaux souvenirs restent privés|一部の新しい思い出は非公開です|Algumas novas lembranças são privadas|Einige neue Erinnerungen sind privat|일부 새 추억은 비공개예요
Pride line|Dedicatoria|Dedica|Hommage|自慢のひと言|Dedicatória|Widmung|자랑 한마디
Choose which to save|Elige qué guardar|Scegli cosa salvare|Choisir la version à enregistrer|保存する内容を選択|Escolha o que salvar|Auswahl zum Speichern|저장할 내용 선택
You’re offline. Stay on this page and save when connected.|Sin conexión. Quédate aquí y guarda cuando vuelva la conexión.|Sei offline. Resta qui e salva quando torni online.|Vous êtes hors ligne. Restez ici et enregistrez au retour de la connexion.|オフラインです。このページのまま再接続後に保存してください。|Sem conexão. Fique aqui e salve quando a conexão voltar.|Du bist offline. Bleib hier und speichere nach dem Verbinden.|오프라인이에요. 이 페이지에서 다시 연결되면 저장하세요.
Sign in or start an album within 30 minutes. You can add photos and praise before saving.|Entra o crea un álbum en 30 minutos. Puedes añadir fotos y elogios antes de guardar.|Accedi o crea un album entro 30 minuti. Puoi aggiungere foto e dedica prima di salvare.|Connectez-vous ou créez un album sous 30 minutes. Ajoutez photos et hommage avant d’enregistrer.|30分以内にログインするかアルバムを作成してください。保存前に写真と自慢のひと言を追加できます。|Entre ou crie um álbum em até 30 minutos. Adicione fotos e elogios antes de salvar.|Melde dich innerhalb von 30 Minuten an oder erstelle ein Album. Vor dem Speichern kannst du Fotos und Lob ergänzen.|30분 안에 로그인하거나 앨범을 만드세요. 저장 전에 사진과 자랑 한마디를 추가할 수 있어요.
Write your own pride statement. Check facts and mark unknowns. Verify allergens and safety. Recipes are not certified.|Escribe tú la dedicatoria. Verifica los datos e indica lo que no sepas. Comprueba los alérgenos y la seguridad alimentaria. Las recetas no están certificadas.|Scrivi personalmente la dedica. Verifica i fatti e segnala ciò che non sai. Controlla allergeni e sicurezza alimentare. Le ricette non sono certificate.|Rédigez vous-même votre dédicace. Vérifiez les faits et indiquez les inconnues. Vérifiez les allergènes et la sécurité alimentaire. Les recettes ne sont pas certifiées.|自慢のひと言は記録者自身が書いてください。事実を確認し、不明な点は不明と明記してください。食品の安全性は認証されていません。アレルゲンと安全性は各自で確認してください。|Escreva sua própria dedicatória. Verifique os fatos e indique o que não souber. Verifique os alérgenos e a segurança alimentar. As receitas não são certificadas.|Schreibe die Widmung selbst. Prüfe die Angaben und kennzeichne Unbekanntes. Prüfe Allergene und Lebensmittelsicherheit. Die Rezepte sind nicht zertifiziert.|자랑 한마디는 기록자가 직접 써 주세요. 사실을 확인하고 모르는 부분은 표시해 주세요. 식품 안전 인증을 받은 레시피가 아니므로 알레르기 유발 성분과 안전 조건을 직접 확인하세요.
The recipe license does not allow adaptation of photos, stories or letters.|La licencia de la receta no autoriza a adaptar fotos, historias ni cartas.|La licenza della ricetta non autorizza a modificare foto, racconti o lettere.|La licence de la recette ne permet pas d’adapter les photos, les récits ou les lettres.|レシピのライセンスには、写真、思い出、手紙の改変許可は含まれません。|A licença da receita não permite adaptar fotos, histórias ou cartas.|Die Rezeptlizenz erlaubt keine Bearbeitung von Fotos, Geschichten oder Briefen.|레시피 이용 허락에는 사진, 이야기, 편지의 각색 권한이 포함되지 않습니다.
Photos are stored privately on Alibaba Cloud in Singapore. Uploads from mainland China transfer photos to Singapore.|Las fotos se guardan de forma privada en Alibaba Cloud en Singapur. Las fotos subidas desde China continental se transfieren a Singapur.|Le foto sono archiviate in uno spazio privato su Alibaba Cloud a Singapore. Le foto caricate dalla Cina continentale vengono trasferite a Singapore.|Les photos sont stockées dans un espace privé sur Alibaba Cloud à Singapour. Les photos envoyées depuis la Chine continentale sont transférées à Singapour.|写真はシンガポールにある Alibaba Cloud の非公開領域に保存されます。中国本土からアップロードした写真はシンガポールに転送されます。|As fotos são armazenadas em um espaço privado da Alibaba Cloud em Singapura. As fotos enviadas da China continental são transferidas para Singapura.|Fotos werden in einem privaten Bereich der Alibaba Cloud in Singapur gespeichert. Beim Hochladen vom chinesischen Festland werden sie nach Singapur übertragen.|사진은 싱가포르의 Alibaba Cloud 비공개 저장소에 보관됩니다. 중국 본토에서 업로드한 사진은 싱가포르로 전송됩니다.
Photos are stored privately on Alibaba Cloud in Shanghai.|Las fotos se guardan de forma privada en Alibaba Cloud en Shanghái.|Le foto sono archiviate in uno spazio privato su Alibaba Cloud a Shanghai.|Les photos sont stockées dans un espace privé sur Alibaba Cloud à Shanghai.|写真は上海にある Alibaba Cloud の非公開領域に保存されます。|As fotos são armazenadas em um espaço privado da Alibaba Cloud em Xangai.|Fotos werden in einem privaten Bereich der Alibaba Cloud in Shanghai gespeichert.|사진은 상하이의 Alibaba Cloud 비공개 저장소에 보관됩니다.
Visitors worldwide can view photos you choose to share publicly. Copies already saved may remain after you withdraw them.|Las fotos que decidas publicar serán visibles en todo el mundo. Al retirarlas, pueden quedar copias guardadas.|Le foto che scegli di pubblicare sono visibili in tutto il mondo. Dopo il ritiro possono rimanere copie già salvate.|Les photos que vous choisissez de publier sont visibles dans le monde entier. Les copies déjà enregistrées peuvent subsister après le retrait.|公開した写真は世界中の人が閲覧できます。公開を取り消しても、保存済みのコピーは残ることがあります。|As fotos que você decidir publicar poderão ser vistas no mundo inteiro. Cópias já salvas podem permanecer após a retirada.|Veröffentlichte Fotos sind weltweit sichtbar. Bereits gespeicherte Kopien können nach dem Zurückziehen erhalten bleiben.|직접 공개한 사진은 전 세계에서 볼 수 있습니다. 공개를 취소해도 이미 저장된 사본은 남을 수 있습니다.
Sign up|Registrarse|Registrati|S’inscrire|新規登録|Cadastrar-se|Registrieren|회원가입
Browse family recipes without signing in|Ver recetas familiares sin iniciar sesión|Sfoglia le ricette di famiglia senza accedere|Voir les recettes de famille sans se connecter|ログインせずにみんなの家庭のレシピを見る|Ver receitas de família sem entrar|Familienrezepte ohne Anmeldung ansehen|로그인 없이 다른 집 레시피 보기
Copy “Organize recipe” prompt|Copiar instrucciones para «Organizar receta»|Copia istruzioni per «Organizza ricetta»|Copier la consigne « Organiser la recette »|「レシピをまとめる」の指示をコピー|Copiar instruções de “Organizar receita”|Anweisung „Rezept ordnen“ kopieren|‘레시피 정리’ 지침 복사
Import recipe|Importar receta|Importa ricetta|Importer la recette|レシピを取り込む|Importar receita|Rezept importieren|레시피 가져오기
No public recipes yet.|Aún no hay recetas públicas.|Non ci sono ancora ricette pubbliche.|Aucune recette publique pour le moment.|まだ公開レシピはありません。|Ainda não há receitas públicas.|Noch keine öffentlichen Rezepte.|아직 공개된 레시피가 없어요.
Create a share card|Crear tarjeta para compartir|Crea una scheda da condividere|Créer une carte à partager|シェア用カードを作る|Criar cartão para compartilhar|Karte zum Teilen erstellen|공유 카드 만들기
This cover photo is private.|La foto de portada es privada.|La foto di copertina è privata.|La photo de couverture est privée.|表紙の写真は非公開です。|A foto de capa é privada.|Dieses Titelbild ist privat.|표지 사진은 비공개예요.
Leave unchecked to keep this photo private. If selected, it appears on all public versions.|Si no marcas la casilla, la foto será privada. Si la marcas, aparecerá en todas las versiones públicas.|Se non selezioni la casella, la foto resta privata. Se la selezioni, appare in tutte le versioni pubbliche.|Cochez pour afficher la photo sur toutes les versions publiques. Sinon, elle reste privée.|選択するとすべての公開版に写真が表示されます。選択しない場合は非公開です。|Marque para exibir a foto em todas as versões públicas. Caso contrário, ela ficará privada.|Aktiviere das Kästchen, um das Foto in allen öffentlichen Versionen zu zeigen. Sonst bleibt es privat.|선택하면 모든 공개 버전에 사진이 표시돼요. 선택하지 않으면 비공개로 유지돼요.
This cover photo is public.|La foto de portada es pública.|La foto di copertina è pubblica.|La photo de couverture est publique.|表紙の写真は公開中です。|A foto de capa é pública.|Das Titelbild ist öffentlich.|표지 사진이 공개되어 있어요.
Let me brag about Mum for a minute.|Hoy quiero presumir de mi mamá.|Oggi vi racconto quanto è brava la mia mamma.|Aujourd’hui, laissez-moi vous dire à quel point ma mère est formidable.|今日はちょっと、うちの母の自慢をさせてください。|Hoje eu quero contar ao mundo como minha mãe é incrível.|Heute muss ich euch einfach von meiner Mama vorschwärmen.|오늘은 우리 엄마 자랑 좀 할게요.
I eat. Mum laughs and says, “It’s easy.” Then she tells me she can hear when it’s ready, and suddenly I have a dozen questions. A family across the world can listen for free, try her method and send a photo back.|Yo como y mamá se ríe. «Si es facilísimo», dice. Pero cuando me cuenta que sabe por el sonido cuándo está listo, me surgen mil preguntas. Una familia al otro lado del mundo puede escucharla gratis, probar su receta y mandarle una foto del plato.|Io mangio e la mamma ride. «Ma è facilissimo!» Poi mi dice che capisce dal rumore quando è pronto e mi vengono mille domande. Una famiglia dall’altra parte del mondo può ascoltarla gratis, provare la sua ricetta e mandarle una foto del piatto.|Moi, je mange. Maman rit et dit que c’est tout simple. Puis elle m’explique qu’au bruit, elle sait quand c’est prêt. Et là, j’ai mille questions. À l’autre bout du monde, une famille peut l’écouter gratuitement, essayer sa recette et lui envoyer une photo du plat.|私は食べる係。母は「こんなの簡単よ」と笑う。でも「音を聞けば出来上がりがわかる」と言われると、聞きたいことが次々に出てくる。地球の裏側の家族も、母の話を無料で聞いて、同じように作って、できた一皿の写真を母に送れる。|Eu como e minha mãe ri. “É tão fácil!” Aí ela conta que sabe pelo som quando está pronto, e eu já tenho mil perguntas. Uma família do outro lado do mundo pode ouvir de graça o que ela conta, testar a receita e mandar para ela uma foto do prato.|Ich esse und Mama lacht. „Das ist doch ganz einfach!“ Dann erzählt sie mir, dass sie am Geräusch hört, wann das Essen fertig ist. Auf einmal habe ich tausend Fragen. Eine Familie am anderen Ende der Welt kann ihr kostenlos zuhören, das Gericht nachkochen und ihr ein Foto davon schicken.|저는 먹기 바쁘고 엄마는 “이게 뭐가 어렵다고” 하며 웃으세요. 그런데 소리만 들어도 다 익었는지 아신다는 말에 묻고 싶은 게 한가득 생겼어요. 지구 반대편에 사는 가족도 엄마 이야기를 무료로 듣고 그대로 만들어서 완성한 한 접시를 사진으로 찍어 엄마에게 보내 드릴 수 있어요.
Start recording|Empezar a anotar|Inizia a scrivere|Commencer à écrire|書き始める|Começar a anotar|Rezept aufschreiben|기록 시작하기
One dish, many families.|Un mismo plato, una receta por familia.|Un piatto, una ricetta per ogni famiglia.|Un même plat, à chaque famille sa recette.|同じ料理でも、作り方は家族の数だけ。|O mesmo prato, cada família com seu jeito.|Ein Gericht, in jeder Familie anders.|같은 요리도 집집마다 달라요.
Places describe the families who passed a recipe down. Share any style of cooking. Similar recipes stay independent. We do not judge authenticity, invention or cultural ownership.|El lugar indica de dónde viene la familia que transmitió la receta. Puedes compartir platos de cualquier tradición. Las recetas parecidas se conservan por separado. No decidimos cuál es la auténtica, quién inventó el plato ni a qué cultura pertenece.|Il luogo indica la provenienza della famiglia che ha tramandato la ricetta. Puoi condividere piatti di qualsiasi tradizione. Le ricette simili restano separate. Non stabiliamo quale sia quella autentica, chi abbia inventato il piatto o a quale cultura appartenga.|Le lieu indique d’où vient la famille qui a transmis la recette. Toutes les cuisines sont les bienvenues. Les recettes similaires restent distinctes. Nous ne décidons ni de l’authenticité d’un plat, ni de son inventeur, ni de la culture à laquelle il appartient.|地域は、レシピを伝えてきた家族の出身地を表します。どの土地の料理でも紹介できます。似たレシピもそれぞれ残します。どれが本場の味か、誰が考案したか、どの文化に属するかをここで決めることはありません。|O lugar indica de onde vem a família que passou a receita adiante. Você pode compartilhar pratos de qualquer tradição. Receitas parecidas ficam separadas. Não decidimos qual é a autêntica, quem inventou o prato ou a que cultura ele pertence.|Der Ort zeigt, woher die Familie stammt, die das Rezept weitergegeben hat. Alle Küchen sind willkommen. Ähnliche Rezepte bleiben eigenständig. Wir entscheiden weder, welches Rezept echt ist, noch wer das Gericht erfunden hat oder zu welcher Kultur es gehört.|지역은 조리법을 전해 온 가족의 고향을 뜻해요. 어느 지역의 요리든 소개할 수 있어요. 비슷한 조리법도 각각 보존해요. 어떤 조리법이 정통인지, 누가 요리를 처음 만들었는지, 어느 문화에 속하는지는 저희가 판단하지 않아요.
Respect every family.|Respetemos a todas las familias.|Rispettiamo ogni famiglia.|Respectons chaque famille.|どの家族にも敬意を。|Vamos respeitar todas as famílias.|Respekt für jede Familie.|모든 가족을 존중해 주세요.
Community safety|Seguridad de la comunidad|Sicurezza della comunità|Sécurité de la communauté|コミュニティの安全|Segurança da comunidade|Sicherheit in der Community|커뮤니티 안전
Checks include drafts and new private letters. You can withdraw or appeal a paused submission. Review does not publish it or certify food safety.|Los borradores y las cartas privadas nuevas también se revisan automáticamente. Si se pausa la publicación, puedes retirar la solicitud o apelar. La revisión no publica el contenido ni certifica la seguridad alimentaria.|Anche le bozze e le nuove lettere private sono controllate automaticamente. Se la pubblicazione è sospesa, puoi ritirare la richiesta o fare ricorso. La verifica non pubblica il contenuto né certifica la sicurezza alimentare.|Les brouillons et les nouvelles lettres privées sont aussi vérifiés automatiquement. Si la publication est suspendue, vous pouvez retirer la demande ou faire appel. L’examen ne publie pas le contenu et ne garantit pas la sécurité alimentaire.|下書きと新しい私信も自動チェックの対象です。公開が保留された場合は、申請の取り下げや異議申し立てができます。審査によって自動で公開されることはなく、食品の安全性も保証されません。|Rascunhos e novas cartas privadas também passam por verificação automática. Se a publicação for suspensa, você pode retirar o pedido ou recorrer. A análise não publica o conteúdo nem certifica a segurança dos alimentos.|Auch Entwürfe und neue private Briefe werden automatisch geprüft. Wird die Veröffentlichung ausgesetzt, kannst du den Antrag zurückziehen oder Einspruch einlegen. Durch die Prüfung wird der Beitrag weder veröffentlicht noch die Sicherheit des Gerichts bestätigt.|초안과 새 비공개 편지도 자동으로 검사해요. 공개가 보류되면 신청을 철회하거나 이의를 제기할 수 있어요. 검토를 마쳐도 자동으로 공개되지 않으며 식품 안전을 보증하지 않아요.
Invite a friend to interview their family too.|¿Y si invitas a alguien a entrevistar también a su familia?|Invita un amico a intervistare anche la sua famiglia.|Et si on invitait un ami à interviewer sa famille aussi ?|友だちも誘って、それぞれの家でインタビューしてみない？|Que tal convidar um amigo para entrevistar a família dele também?|Lade jemanden ein, auch die eigene Familie zu interviewen.|친구랑 각자 집에서 가족을 인터뷰해 볼까요?
This New Year, we’re both kitchen reporters. Let’s see who gets the first laugh!|Este Año Nuevo, tú y yo somos periodistas de cocina. ¡A ver quién consigue la primera carcajada!|A Capodanno facciamo i reporter in cucina. Vediamo chi riesce per primo a far ridere chi cucina!|Pour le Nouvel An, on joue les reporters en cuisine. Qui décrochera le premier éclat de rire ?|今年のお正月は、二人で台所の記者になろう。先に家族を笑わせるのはどっちかな？|Neste Ano-Novo, vamos ser repórteres de cozinha. Quem arranca a primeira risada?|Zum Neujahrsfest sind wir beide Küchenreporter. Mal sehen, wer seine Familie zuerst zum Lachen bringt!|이번 설엔 우리 둘 다 부엌 기자야. 누가 먼저 가족을 웃게 하나 보자!
“Mum, look who made it across the ocean!”|«¡Mamá, mira! ¡Al otro lado del océano también han preparado tu plato!»|«Mamma, guarda! Anche dall’altra parte dell’oceano hanno preparato il tuo piatto!»|« Maman, regarde ! Quelqu’un a fait ton plat de l’autre côté de l’océan ! »|「お母さん、見て！ 海の向こうでもお母さんの料理を作ってくれたよ！」|“Mãe, olha! Fizeram seu prato do outro lado do oceano!”|„Mama, schau mal! Sogar auf der anderen Seite des Ozeans hat jemand dein Gericht nachgekocht!“|“엄마, 이것 좀 봐요! 바다 건너에서도 엄마 요리를 따라 만들었대요!”
Both family managers can write once you accept.|Si aceptas, quienes administran los dos álbumes podrán escribirse.|Se accetti, i responsabili dei due album potranno scriversi.|Si tu acceptes, les responsables des deux albums pourront s’écrire.|承諾すると、両家の管理者が手紙をやり取りできます。|Se você aceitar, os responsáveis pelos dois álbuns poderão trocar cartas.|Wenn du zustimmst, können die beiden Personen, die die Alben verwalten, einander schreiben.|수락하면 두 가족의 관리자가 서로 편지를 주고받을 수 있어요.
Closing prevents new requests in either direction.|Al cerrar, ninguna de las dos familias podrá enviar otra solicitud.|Dopo la chiusura nessuna delle due famiglie potrà inviare altre richieste.|Une fois l’échange clos, aucune des deux familles ne pourra envoyer de nouvelle demande.|終了すると、どちらの家族からも再申請できません。|Após o encerramento, nenhuma das famílias poderá enviar outro pedido.|Danach kann keine der beiden Familien eine neue Anfrage stellen.|종료하면 어느 쪽도 다시 신청할 수 없어요.
Letters appear only in the two managers’ inboxes. Omit addresses, IDs and private details shared without permission. Letters are not end-to-end encrypted.|Las cartas solo aparecen en los buzones de quienes administran ambos álbumes. No envíes direcciones ni documentos de identidad. Comparte datos privados solo con permiso. Las cartas no tienen cifrado de extremo a extremo.|Le lettere compaiono solo nelle caselle dei due responsabili. Non inviare indirizzi o documenti d’identità. Condividi dati privati solo con il consenso degli interessati. Le lettere non hanno crittografia end-to-end.|Les lettres ne s’affichent que dans les boîtes des deux responsables. N’envoie ni adresse ni pièce d’identité. Ne partage des informations privées qu’avec l’accord des personnes concernées. Les lettres ne sont pas chiffrées de bout en bout.|手紙は両家の管理者の受信箱にのみ表示されます。住所や身分証、本人の同意を得ていない私的な情報は送らないでください。手紙はエンドツーエンドで暗号化されていません。|As cartas aparecem apenas nas caixas de entrada dos dois responsáveis. Não envie endereços nem documentos de identidade. Só compartilhe dados privados com autorização. As cartas não têm criptografia de ponta a ponta.|Briefe erscheinen nur in den Postfächern der beiden Personen, die die Alben verwalten. Sende keine Adressen oder Ausweise und teile Privates nur mit Zustimmung. Briefe sind nicht Ende-zu-Ende-verschlüsselt.|편지는 두 가족 관리자의 편지함에만 표시돼요. 주소나 신분증, 동의받지 않은 사적인 내용은 보내지 마세요. 편지에는 종단 간 암호화가 적용되지 않아요.
Neither family can write or request again. Existing letters remain.|Ninguna familia podrá volver a escribir ni enviar otra solicitud. Las cartas anteriores se conservan.|Nessuna delle due famiglie potrà più scrivere o inviare nuove richieste. Le lettere già inviate restano.|Aucune des deux familles ne pourra plus écrire ni envoyer de demande. Les lettres déjà envoyées seront conservées.|どちらの家族も手紙の送信や再申請ができなくなります。これまでの手紙は残ります。|Nenhuma das famílias poderá voltar a escrever ou fazer outro pedido. As cartas já enviadas serão mantidas.|Keine der beiden Familien kann mehr schreiben oder erneut anfragen. Bisherige Briefe bleiben erhalten.|두 가족 모두 더 이상 편지를 보내거나 다시 신청할 수 없어요. 이미 보낸 편지는 남아요.
Share this letter and sender with moderators and end correspondence.|Acepto compartir esta carta y el nombre del remitente con el equipo de moderación y poner fin a la correspondencia.|Acconsento a condividere questa lettera e il nome del mittente con i moderatori e a chiudere la corrispondenza.|J’accepte de transmettre cette lettre et le nom de son auteur à l’équipe de modération et de mettre fin à l’échange.|この手紙の内容と差出人名を運営に伝えて確認を依頼し、文通を終了することに同意します。|Concordo em compartilhar esta carta e o nome do remetente com a equipe de moderação e encerrar a troca de cartas.|Ich stimme zu, diesen Brief samt Absendernamen an das Moderationsteam weiterzugeben und den Briefwechsel zu beenden.|이 편지의 내용과 보낸 사람의 이름을 운영진에게 검토용으로 전달하고 편지 교환을 종료하는 데 동의해요.
Sign in to request correspondence|Entra para solicitar correspondencia|Accedi per chiedere di scrivere|Connectez-vous pour demander à correspondre|ログインして文通を申し込む|Entre para solicitar correspondência|Zum Anfragen eines Briefwechsels anmelden|로그인하고 편지 교환 신청하기
Share memories one at a time|Comparte cada recuerdo por separado|Condividi un ricordo alla volta|Partagez chaque souvenir séparément|思い出は一つずつ公開|Compartilhe uma lembrança por vez|Erinnerungen einzeln teilen|추억은 하나씩 공개해요
Family location is public. Distances use reference points, never device location.|La ubicación familiar es pública. Las distancias se estiman por zonas, sin localizar el dispositivo.|La zona della famiglia è pubblica. Le distanze usano punti di riferimento, non la posizione del dispositivo.|La région familiale est publique. Les distances se fondent sur des repères géographiques, sans géolocaliser votre appareil.|家族の地域は公開されます。距離は地域の代表地点で計算し、端末の位置情報は使いません。|A região da família é pública. A distância usa pontos de referência, sem localizar o aparelho.|Die Familienregion ist öffentlich. Entfernungen beruhen auf regionalen Bezugspunkten, ohne Geräteortung.|가족의 지역은 공개돼요. 거리는 지역 대표 지점으로 계산하고 기기 위치는 사용하지 않아요.
Ask before writing|Pregunta antes de escribir|Chiedi prima di scrivere|Demandez avant d’écrire|手紙を書く前にひと声|Pergunte antes de escrever|Erst fragen, dann schreiben|편지를 쓰기 전에 먼저 물어보세요
If something feels wrong|Si algo te incomoda|Se qualcosa ti mette a disagio|Si quelque chose vous dérange|気になることがあったら|Se algo incomodar|Wenn dich etwas stört|불편한 일이 있다면
Import again|Volver a importar|Importa di nuovo|Réimporter|再読み込み|Importar novamente|Erneut importieren|다시 가져오기
Paste into the same chat and bring back the full reply.|Pégalo en el mismo chat y trae la respuesta completa.|Incolla nella stessa chat e riporta tutta la risposta.|Collez dans la même conversation et rapportez la réponse complète.|同じチャットに貼り付け、返答を丸ごと持ち帰ります。|Cole na mesma conversa e traga a resposta completa.|Im selben Chat einfügen und die ganze Antwort mitbringen.|같은 대화에 붙여 넣고 답변 전체를 가져오세요.
Before publishing, ask about|Antes de publicar, pregunta por|Prima di pubblicare chiedi|À demander avant publication|公開前に確認すること|Antes de publicar, pergunte sobre|Vor dem Veröffentlichen nachfragen|공개 전에 물어볼 것
Ask your AI about memories only. Paste “Organize recipe” into the same chat. The recipe and pride line stay unchanged.|Habla con la IA solo de recuerdos. Pega «Organizar receta» en el mismo chat. La receta y tu elogio no cambian.|Parla con l’IA solo dei ricordi. Incolla «Organizza ricetta» nella stessa chat. La ricetta e la dedica non cambiano.|Parlez seulement des souvenirs avec l’IA. Collez « Organiser la recette » dans la même discussion. La recette et le mot de fierté restent intacts.|AIと思い出だけを話し、同じチャットに「レシピをまとめる」を貼り付けてください。レシピと自慢の言葉は変わりません。|Fale com a IA só sobre lembranças. Cole «Organizar receita» na mesma conversa. A receita e o elogio não mudam.|Sprich mit der KI nur über Erinnerungen. Füge „Rezept ordnen“ im selben Chat ein. Rezept und Lob bleiben unverändert.|AI와 추억만 이야기하고 같은 대화에 ‘레시피 정리’를 붙여 넣으세요. 레시피와 자랑 한마디는 그대로예요.
New mail or request|Carta o solicitud nueva|Nuova lettera o richiesta|Nouvelle lettre ou demande|新着の手紙・申請|Nova carta ou solicitação|Neuer Brief oder neue Anfrage|새 편지 또는 요청
Import whole document|Importar documento completo|Importa il documento intero|Importer le document entier|文書を丸ごと取り込む|Importar documento inteiro|Ganzes Dokument importieren|문서 전체 가져오기
Record Mum’s signature dish|Anotar la especialidad de mamá|Annota la specialità della mamma|Noter la spécialité de maman|母の得意料理を記録する|Registrar a especialidade da mãe|Mamas Spezialität festhalten|엄마의 대표 요리 기록하기
Save our family’s signature dish|Guardar la especialidad de casa|Conserva la specialità di casa|Garder la spécialité familiale|わが家の得意料理を残す|Guardar a especialidade da família|Unser Familiengericht festhalten|우리 집 대표 요리 기록하기
Copy interview prompts|Copiar instrucciones|Copia le istruzioni|Copier les consignes|取材の指示をコピー|Copiar instruções|Anleitung kopieren|인터뷰 지침 복사
Bring back your recipe|Trae tu receta|Importa la ricetta|Importer la recette|レシピを取り込む|Importe a receita|Rezept importieren|레시피 가져오기
Next · import recipe|Siguiente · importar receta|Avanti · importa ricetta|Suite · importer la recette|次へ · レシピを取り込む|Avançar · importar receita|Weiter · Rezept importieren|다음 · 레시피 가져오기
Write it myself|Escribir a mano|Scrivo io|Écrire moi-même|自分で書く|Escrever à mão|Selbst schreiben|직접 쓰기
Step photo|Foto del paso|Foto del passaggio|Photo de l’étape|手順の写真|Foto da etapa|Foto zum Schritt|단계 사진
Change photo|Cambiar foto|Cambia foto|Changer la photo|写真を変更|Trocar foto|Foto ändern|사진 변경
Cover photo · optional, compressed copies only|Foto de portada opcional, solo copias comprimidas|Foto di copertina facoltativa, solo copie compresse|Photo de couverture facultative, copies compressées uniquement|表紙写真（任意、圧縮版のみ保存）|Foto de capa opcional, apenas cópias comprimidas|Titelbild · optional, nur komprimierte Kopien|표지 사진 · 선택, 압축본만 저장
Share measurement photos · optional|Compartir fotos de medidas · opcional|Condividi foto delle dosi · facoltativo|Partager les photos des mesures · facultatif|分量の写真を公開（任意）|Compartilhar fotos de medidas · opcional|Mengenfotos teilen · optional|계량 사진 공개 · 선택
Some photos are still private.|Algunas fotos siguen siendo privadas.|Alcune foto restano private.|Certaines photos restent privées.|非公開のままの写真があります。|Algumas fotos continuam privadas.|Einige Fotos bleiben privat.|일부 사진은 비공개로 유지됩니다.
Share step photos · optional|Compartir fotos de los pasos · opcional|Condividi foto dei passaggi · facoltativo|Partager les photos des étapes · facultatif|手順の写真を公開（任意）|Compartilhar fotos das etapas · opcional|Schrittfotos teilen · optional|단계 사진 공개 · 선택
Family measure|Medida familiar|Misura di famiglia|Mesure familiale|わが家の量り方|Medida da família|Familienmaß|우리 집 계량법
Measurement basis|Base de medición|Metodo di misura|Méthode de mesure|計量の根拠|Base da medida|Messgrundlage|측정 근거
Remove ingredient|Quitar ingrediente|Rimuovi ingrediente|Retirer l’ingrédient|材料を削除|Remover ingrediente|Zutat entfernen|재료 삭제
Remove step|Quitar paso|Rimuovi passaggio|Retirer l’étape|手順を削除|Remover etapa|Schritt entfernen|단계 삭제
Delete memory|Borrar recuerdo|Elimina ricordo|Supprimer le souvenir|思い出を削除|Excluir memória|Erinnerung löschen|추억 삭제
Add the ingredient name or step.|Añade el ingrediente o el paso.|Inserisci l’ingrediente o il passaggio.|Ajoutez l’ingrédient ou l’étape.|材料名か手順を入力してください。|Inclua o ingrediente ou a etapa.|Zutat oder Schritt ergänzen.|재료명이나 단계를 입력하세요.
Check amount, unit and measurement basis.|Revisa cantidad, unidad y método de medición.|Verifica quantità, unità e metodo di misura.|Vérifiez la quantité, l’unité et la méthode de mesure.|分量・単位・計量方法を確認してください。|Confira quantidade, unidade e método de medição.|Menge, Einheit und Messgrundlage prüfen.|분량과 단위, 측정 근거를 확인하세요.
Keep each step on one line. Add another step with +.|Un paso por línea. Añade otro con +.|Un passaggio per riga. Aggiungine un altro con +.|Une étape par ligne. Ajoutez-en une avec +.|手順は1行ずつ。＋で追加できます。|Uma etapa por linha. Adicione outra com +.|Ein Schritt pro Zeile. Mit + weitere hinzufügen.|한 줄에 한 단계씩 적고 +로 추가하세요.
Preview and edit|Ver y editar|Anteprima e modifica|Aperçu et modification|確認して編集|Pré-visualizar e editar|Ansehen und bearbeiten|미리 보고 수정하기
Use a complete recipe line or clear this highlight.|Usa una línea completa de la receta o borra este punto.|Usa una riga intera della ricetta o cancella il punto.|Reprenez une ligne entière de la recette ou effacez ce point.|レシピの1行をそのまま使うか、この欄を空にしてください。|Use uma linha completa da receita ou apague o destaque.|Ganze Rezeptzeile übernehmen oder Feld leeren.|레시피 한 줄을 그대로 쓰거나 이 칸을 비우세요.
Start interview|Iniciar entrevista|Inizia l’intervista|Commencer l’entretien|取材を始める|Iniciar entrevista|Interview starten|인터뷰 시작
Organize recipe|Organizar receta|Organizza ricetta|Organiser la recette|レシピをまとめる|Organizar receita|Rezept ordnen|레시피 정리
Import & publish|Importar y publicar|Importa e pubblica|Importer et publier|取り込み・公開|Importar e publicar|Importieren und veröffentlichen|가져오기 및 공개
Paste into a new AI chat.|Pega en un chat nuevo de IA.|Incolla in una nuova chat IA.|Collez dans une nouvelle discussion IA.|新しいAIチャットに貼り付けてください。|Cole em um novo chat de IA.|In einen neuen KI-Chat einfügen.|새 AI 대화에 붙여넣으세요.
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
Copied|Copiado|Copiato|Copié|コピー済み|Copiado|Kopiert|복사됨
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
Contribute|Colaborar|Contribuisci|Participer|参加する|Contribuir|Mitmachen|참여
Privacy & terms|Privacidad y uso|Privacy e condizioni|Confidentialité et conditions|プライバシーと規約|Privacidade e termos|Datenschutz und Regeln|개인정보 및 약관
Lunar New Year|Año Nuevo lunar|Capodanno lunare|Nouvel An lunaire|春節|Ano Novo Lunar|Mondneujahr|설날
Home for Lunar New Year · Interview Mum|A casa por el Año Nuevo lunar · Entrevista a mamá|A casa per il Capodanno lunare · Intervista la mamma|En famille pour le Nouvel An lunaire · Interview de maman|春節の帰省に、お母さんをインタビュー|Em casa no Ano Novo Lunar · Entreviste a mãe|Zum Mondneujahr daheim · Interview mit Mama|설날에 집에서 엄마 인터뷰하기
Interview Mum this Lunar New Year|Entrevista a mamá este Año Nuevo lunar|Intervista la mamma per il Capodanno lunare|Interviewe maman pour le Nouvel An lunaire|春節は母にインタビュー|Entreviste a mãe neste Ano Novo Lunar|Interviewe Mama zum Mondneujahr|이번 설날엔 엄마를 인터뷰해요
Mum, I’m working.|Mamá, estoy trabajando.|Mamma, sto lavorando.|Maman, je travaille !|母さん、取材中だよ。|Mãe, estou trabalhando.|Mama, ich arbeite.|엄마, 나 노는 거 아니야.
You’re my cover story!|¡Hoy sales en portada!|Sei tu in copertina!|C’est toi qui fais la une !|今日の主役は母さん！|Você é a capa de hoje!|Du bist meine Titelstory!|오늘의 주인공은 엄마야!
Want a break from chores and a grin from Mum? Hold up your phone like a microphone. “Mum, if the whole world could try just one of your dishes, which one would steal the show?”|¿Quieres descansar de las tareas y hacer sonreír a mamá? Usa el móvil como micrófono. «Mamá, si el mundo pudiera probar un solo plato tuyo, ¿cuál elegirías?»|Vuoi una pausa dalle faccende e un sorriso della mamma? Usa il telefono come microfono. «Mamma, se il mondo potesse assaggiare un solo tuo piatto, quale sceglieresti?»|Envie de souffler un peu et de faire sourire maman ? Tends ton téléphone comme un micro. « Maman, si le monde entier ne pouvait goûter qu’un seul de tes plats, lequel choisirais-tu ? »|家事をちょっと休んで、お母さんを笑わせよう。スマホをマイクにして「お母さん、世界中の人に一品だけ食べてもらうなら、どれにする？」|Quer uma pausa nas tarefas e um sorriso da mãe? Use o celular como microfone. “Mãe, se o mundo pudesse provar só um prato seu, qual seria?”|Lust auf eine Pause vom Abwasch und ein Lächeln von Mama? Nimm dein Handy als Mikro. „Mama, wenn die ganze Welt nur ein Gericht von dir probieren dürfte, welches wäre es?“|집안일도 잠깐 쉬고 엄마도 웃게 해 볼까요? 휴대폰을 마이크처럼 들고 물어보세요. “엄마, 전 세계에 딱 한 가지 요리를 선보인다면 뭘 고를 거야?”
Pick a fun question|Elige una pregunta|Scegli una domanda|Choisis une question|質問を選ぶ|Escolha uma pergunta|Frage aussuchen|질문 뽑기
Our family cook, front-page news!|¡Nuestra chef en portada!|La nostra chef in prima pagina!|Notre cheffe fait la une !|わが家の料理人が一面に！|Nossa chef na capa!|Unsere Küchenstars auf der Titelseite!|우리 집 요리사가 1면에!
Dinner’s ready!|¡A comer!|A tavola!|À table !|ごはんだよ！|À mesa!|Essen ist fertig!|밥 먹자!
A space for the first family photo.|Un lugar para la primera foto familiar.|Qui ci sarà la prima foto di famiglia.|Une place pour la première photo de famille.|最初の家族写真はここに。|Espaço para a primeira foto de família.|Platz fürs erste Familienfoto.|첫 가족사진을 위한 자리.
No styling needed. Catch the moment someone brings the dish to the table.|No hace falta posar. Basta con ese instante en que el plato llega a la mesa.|Basta una foto di chi porta il piatto in tavola.|Pas besoin de poser. Saisissez l’instant où le plat arrive à table.|料理を食卓に運ぶ瞬間を、そのまま撮ってみよう。|Basta registrar o momento em que o prato chega à mesa.|Fotografiere einfach den Moment, in dem das Essen auf den Tisch kommt.|요리를 식탁에 올리는 순간을 담아 보세요.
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

READING.update(
    labels("""
Translate letter|Traducir carta|Traduci lettera|Traduire le message|手紙を翻訳|Traduzir carta|Brief übersetzen|편지 번역
Copy only this public letter. The translation stays in this tab.|Copia solo esta carta pública. La traducción queda en esta pestaña.|Copia solo questa lettera pubblica. La traduzione resta in questa scheda.|Copiez uniquement ce message public. La traduction reste dans cet onglet.|この公開された手紙の本文だけをコピーします。翻訳はこのタブにのみ表示されます。|Copie apenas esta carta pública. A tradução fica nesta aba.|Nur dieser öffentliche Brief wird kopiert. Die Übersetzung bleibt in diesem Tab.|공개 편지 본문만 복사합니다. 번역은 이 탭에만 표시됩니다.
Show translation|Ver traducción|Mostra traduzione|Voir la traduction|訳文を見る|Ver tradução|Übersetzung zeigen|번역 보기
On-device translation · check the original|Traducción del dispositivo · comprueba el original|Traduzione sul dispositivo · verifica l’originale|Traduction sur cet appareil · vérifier l’original|端末での翻訳・原文もご確認ください|Tradução no aparelho · confira o original|Auf dem Gerät übersetzt · Original prüfen|기기 번역 · 원문도 확인하세요
Family translation|Traducción familiar|Traduzione di famiglia|Traduction de la famille|家族の翻訳|Tradução da família|Übersetzung der Familie|가족 번역
Your temporary translation · check the original|Traducción temporal · revisa el original|Traduzione temporanea · controlla l’originale|Traduction temporaire · vérifier l’original|一時的な翻訳・原文もご確認ください|Tradução temporária · confira o original|Vorläufige Übersetzung · Original prüfen|임시 번역 · 원문도 확인하세요
Download language pack and translate|Descargar idioma y traducir|Scarica la lingua e traduci|Télécharger la langue et traduire|言語をダウンロードして翻訳|Baixar idioma e traduzir|Sprachpaket laden und übersetzen|언어 팩 다운로드 및 번역
Translate with your own AI|Traducir con tu IA|Traduci con la tua IA|Traduire avec votre IA|自分のAIで翻訳|Traduzir com sua IA|Mit eigener KI übersetzen|내 AI로 번역하기
Preview the text|Ver el texto|Anteprima del testo|Aperçu du texte|内容を確認|Ver o texto|Text ansehen|내용 미리보기
Copy translation request|Copiar solicitud de traducción|Copia richiesta di traduzione|Copier la demande de traduction|翻訳の依頼文をコピー|Copiar pedido de tradução|Übersetzungsanfrage kopieren|번역 요청 복사
Paste the whole reply|Pega la respuesta completa|Incolla la risposta completa|Collez la réponse complète|回答をすべて貼り付け|Cole a resposta completa|Ganze Antwort einfügen|답변 전체 붙여넣기
Read side by side|Leer con el original|Leggi con l’originale|Lire avec l’original|原文と読み比べる|Ler com o original|Mit Original lesen|원문과 함께 보기
Copy into a new chat. Only public recipe text and the family quote are included. Your translation disappears on reload.|Pega en un chat nuevo. Solo incluye la receta pública y la frase familiar. Al recargar, la traducción se borra.|Incolla in una nuova chat. Solo ricetta pubblica e frase di famiglia. Ricaricando si perde la traduzione.|Collez dans une nouvelle discussion. Seuls la recette publique et les mots de la famille sont inclus. La traduction disparaît au rechargement.|新しいチャットに貼り付けてください。公開レシピと家族の一言だけです。再読み込みで訳文は消えます。|Cole em uma nova conversa. Apenas a receita pública e a frase da família. A tradução some ao recarregar.|In einen neuen Chat einfügen. Nur öffentliches Rezept und Familienzitat. Beim Neuladen verschwindet die Übersetzung.|새 대화에 붙여넣으세요. 공개 레시피와 가족의 한마디만 포함됩니다. 새로고침하면 번역이 사라집니다.
Ask your AI to check the lines, numbers and units, then paste the complete reply again.|Pide a tu IA que revise líneas, números y unidades y pega la respuesta completa.|Chiedi di verificare righe, numeri e unità e incolla tutta la risposta.|Faites vérifier lignes, nombres et unités puis collez la réponse entière.|行数・数字・単位をAIに確認し、回答全文を貼り直してください。|Peça para conferir linhas, números e unidades e cole a resposta completa.|Zeilen, Zahlen und Einheiten prüfen lassen und die ganze Antwort erneut einfügen.|AI에 줄 수와 숫자, 단위를 확인해 달라고 한 뒤 전체 답변을 다시 붙여넣으세요.
""")
)

READING.update(
    labels("""
See the method|Ver preparación|Preparazione|Voir la préparation|作り方を見る|Ver preparo|Zubereitung|만드는 법
Share this dish ↗|Compartir ↗|Condividi ↗|Partager ↗|シェア ↗|Compartilhar ↗|Teilen ↗|공유 ↗
Make my version|Mi versión|La mia versione|Ma version|わが家版を作る|Minha versão|Meine Variante|우리 집 버전
Leave a Star|Dar una estrella|Dai una stella|Mettre une étoile|星を贈る|Dar estrela|Stern geben|별 보내기
Remove my Star|Quitar mi estrella|Rimuovi la stella|Retirer mon étoile|星を取り消す|Remover estrela|Stern entfernen|별 취소
Adapted from|Adaptado de|Ispirato a|Recette adaptée de|教わった家族|Adaptado de|Nach einem Rezept von|배운 곳
See the cook’s keepsake|Ver el recuerdo de quien cocina|Vedi il ricordo di chi cucina|Voir le souvenir en cuisine|作った人の記念写真を見る|Ver a lembrança de quem cozinha|Erinnerungsfoto ansehen|요리한 분의 기념사진 보기
Open family honors|Ver los logros familiares|Riconoscimenti di famiglia|Fiertés de famille|家族の記念カードを見る|Ver conquistas da família|Familienerfolge ansehen|가족의 자랑 보기
Open recipe card|Ver tarjeta de la receta|Apri scheda della ricetta|Voir la fiche recette|レシピカードを見る|Ver cartão da receita|Rezeptkarte öffnen|레시피 카드 보기
Cooking notes on other versions|Pruebas de otras versiones|Prove di altre versioni|Essais des autres versions|ほかの版で作った記録|Testes de outras versões|Kochberichte zu anderen Versionen|다른 버전으로 만든 기록
Open recreation|Ver cómo le salió|Guarda il risultato|Voir le résultat|作ってみた記録を見る|Ver o resultado|Ergebnis ansehen|따라 만든 기록 보기
Previous|Anterior|Precedente|Précédent|前へ|Anterior|Zurück|이전
Next|Siguiente|Avanti|Suivant|次へ|Próxima|Weiter|다음
On-device|Traducción automática|Traduzione automatica|Traduction automatique|端末翻訳|Tradução automática|Maschinell übersetzt|기기 번역
Unverified family knowledge. Check allergens and local food safety guidance. Clarify uncertain conditions before cooking.|Receta familiar sin verificar. Revisa los alérgenos y las normas locales de seguridad alimentaria. Aclara las dudas antes de cocinar.|Ricetta di famiglia non verificata. Controlla allergeni e indicazioni locali sulla sicurezza alimentare. Chiarisci i dubbi prima di cucinare.|Recette familiale non vérifiée. Vérifiez les allergènes et les recommandations locales de sécurité alimentaire. Éclaircissez les doutes avant de cuisiner.|安全性を検証していない家庭のレシピです。アレルゲンと地域の食品安全指針を確認し、不明点は調理前にご家族に聞いてください。|Receita familiar não verificada. Confira os alérgenos e as orientações locais de segurança alimentar. Tire as dúvidas antes de cozinhar.|Ungeprüftes Familienrezept. Allergene und örtliche Hinweise zur Lebensmittelsicherheit prüfen. Offene Fragen vor dem Kochen klären.|안전성이 검증되지 않은 가정 레시피입니다. 알레르기 유발 물질과 지역 식품 안전 지침을 확인하고 궁금한 점은 요리 전에 물어보세요.
""")
)

READING.update(
    labels("""
One step at a time|Paso a paso|Passo per passo|Pas à pas|一つずつ見る|Passo a passo|Schritt für Schritt|한 단계씩 보기
Show all steps|Ver todos los pasos|Tutti i passaggi|Toutes les étapes|すべて見る|Ver todas as etapas|Alle Schritte|전체 단계 보기
Next step|Siguiente paso|Passo successivo|Étape suivante|次の手順|Próxima etapa|Nächster Schritt|다음 단계
Previous step|Paso anterior|Passo precedente|Étape précédente|前の手順|Etapa anterior|Voriger Schritt|이전 단계
Write to the family|Escribir a la familia|Scrivi alla famiglia|Écrire à la famille|家族に伝える|Escrever à família|Der Familie schreiben|가족에게 글쓰기
Tried it? Write to the family|¿Lo probaste? Cuéntaselo a la familia|Hai provato? Raccontalo alla famiglia|Vous avez essayé ? Écrivez à la famille|作ってみたら、ご家族にひとこと|Experimentou? Conte à família|Ausprobiert? Schreib der Familie|만들어 보셨나요? 가족에게 알려 주세요
You can also ask about a step you found tricky.|También puedes preguntar por algún paso difícil.|Puoi anche chiedere aiuto per un passaggio difficile.|Vous pouvez aussi poser une question sur une étape difficile.|わからなかった手順も質問できます。|Você também pode perguntar sobre uma etapa difícil.|Du kannst auch nach einem schwierigen Schritt fragen.|어려웠던 단계에 대해 물어보셔도 돼요.
Choose a letter type|Elige el tipo de carta|Scegli il tipo di lettera|Choisir un type de lettre|内容を選択|Escolha o tipo de carta|Art des Briefes wählen|글 종류 선택
Letter type|Tipo de carta|Tipo di lettera|Type de lettre|お便りの種類|Tipo de carta|Art des Briefes|글 종류
I made it|¡Me salió!|Ce l’ho fatta!|J’ai réussi !|できました！|Consegui!|Es ist gelungen!|성공했어요
Attempt|Así fue mi intento|Il mio tentativo|Mon essai|作ってみた記録|Minha tentativa|Mein Versuch|시도해 봤어요
Clarification|Pregunta o corrección|Domanda o correzione|Question ou correction|質問・訂正|Pergunta ou correção|Frage oder Korrektur|질문 또는 정정
Safety concern|Aviso de seguridad alimentaria|Sicurezza alimentare|Alerte de sécurité alimentaire|食品安全について|Segurança alimentar|Hinweis zur Lebensmittelsicherheit|식품 안전 주의
What changed|Qué cambié|Cosa ho cambiato|Mes adaptations|変えたところ|O que mudei|Was ich geändert habe|다르게 한 점
Result, reflections or question|Resultado, impresiones o pregunta|Risultato, impressioni o domanda|Résultat, impressions ou question|感想・結果・質問|Resultado, impressões ou pergunta|Ergebnis, Eindrücke oder Frage|결과, 소감 또는 질문
Where you tried it · optional|Lugar de preparación · opcional y público|Dove hai provato · facoltativo e pubblico|Lieu de l’essai · public et facultatif|作った場所・公開は任意|Onde preparou · opcional e público|Kochort · freiwillig und öffentlich|요리한 곳 · 선택 시 공개
Country or territory|País o territorio|Paese o territorio|Pays ou territoire|国・地域|País ou território|Land oder Gebiet|국가 또는 지역
Region · optional|Región · opcional|Regione · facoltativa|Région · facultative|都道府県・任意|Região · opcional|Region · optional|지역 · 선택
City · optional|Ciudad · opcional|Città · facoltativa|Ville · facultative|都市・任意|Cidade · opcional|Ort · optional|도시 · 선택
Photo · optional, compressed copies only|Foto opcional, solo copias comprimidas|Foto facoltativa, solo copie compresse|Photo facultative, copies compressées uniquement|写真は任意、圧縮版のみ保存|Foto opcional, apenas cópias comprimidas|Foto optional, nur komprimierte Kopien|사진 선택 사항, 압축본만 저장
Publish this letter and any supplied location under our family name. No addresses|Acepto publicar esta carta y el lugar indicado con el nombre de mi familia. Sin direcciones.|Autorizzo la pubblicazione della lettera e del luogo indicato a nome della famiglia. Niente indirizzi.|Je publie cette lettre et le lieu indiqué au nom de ma famille. Sans adresse précise.|家族名でこの手紙と入力した地域を公開します。住所は書きません。|Autorizo publicar esta carta e o local informado em nome da família. Sem endereço.|Brief und Ortsangabe unter unserem Familiennamen veröffentlichen. Keine Adressen.|우리 가족 이름으로 이 글과 입력한 지역을 공개합니다. 상세 주소는 적지 않습니다.
Send public letter|Publicar carta|Pubblica la lettera|Publier la lettre|公開する|Publicar carta|Brief veröffentlichen|공개 글 보내기
Share recreation ↗|Compartir mi experiencia ↗|Condividi la prova ↗|Partager mon essai ↗|作った記録をシェア ↗|Compartilhar experiência ↗|Versuch teilen ↗|요리 기록 공유 ↗
Thank you for trying our family’s recipe.|Gracias por probar nuestra receta familiar.|Grazie per aver provato la ricetta di famiglia.|Merci d’avoir essayé notre recette de famille.|うちのレシピを試してくれてありがとう。|Agradecemos por experimentar a receita da nossa família.|Danke, dass ihr unser Familienrezept ausprobiert habt.|우리 가족 레시피로 만들어 주셔서 고마워요.
Send public thanks from our family|Agradecer públicamente en familia|Ringrazia pubblicamente a nome della famiglia|Remercier publiquement au nom de la famille|家族の名前でお礼を公開|Agradecer publicamente em nome da família|Öffentlich im Namen der Familie danken|가족 이름으로 감사 인사 공개
Withdraw thanks|Retirar agradecimiento|Ritira il ringraziamento|Retirer les remerciements|お礼を取り下げる|Retirar agradecimento|Dank zurücknehmen|감사 인사 취소
Read and thank them|Leer y agradecer|Leggi e ringrazia|Lire et remercier|読んでお礼を伝える|Ler e agradecer|Lesen und danken|읽고 감사 전하기
The family sent their thanks|La familia te dio las gracias|La famiglia ha ringraziato|La famille vous remercie|ご家族からお礼が届きました|A família agradeceu|Die Familie bedankt sich|가족이 감사를 전했어요
Letter deleted.|Carta eliminada.|Lettera eliminata.|Lettre supprimée.|便りを削除しました。|Carta excluída.|Brief gelöscht.|편지를 삭제했습니다.
With photo|Con foto|Con foto|Avec photo|写真付き|Com foto|Mit Foto|사진 첨부
Delete letter|Eliminar carta|Elimina lettera|Supprimer la lettre|便りを削除|Excluir carta|Brief löschen|편지 삭제
This permanently deletes the letter and any attached photo.|La carta y la foto adjunta se eliminarán de forma permanente.|La lettera e l’eventuale foto allegata saranno eliminate definitivamente.|La lettre et son éventuelle photo seront supprimées définitivement.|便りと添付写真は削除され、元に戻せません。|A carta e a foto anexada serão excluídas permanentemente.|Der Brief und ein angehängtes Foto werden endgültig gelöscht.|편지와 첨부 사진은 삭제되며 복구할 수 없습니다.
My favorites|Mis favoritos|I miei preferiti|Mes favoris|お気に入り|Meus favoritos|Meine Favoriten|내 즐겨찾기
My agreements|Clasificaciones que apoyé|Classificazioni che ho approvato|Classements que j’ai approuvés|賛成した判定|Classificações que apoiei|Meine Zustimmungen|내가 동의한 판정
Currently unavailable|No disponible por ahora|Al momento non disponibile|Indisponible pour le moment|現在表示できません|Indisponível no momento|Derzeit nicht verfügbar|지금은 볼 수 없어요
Star a dish to save it here.|Dale una estrella a un plato para guardarlo aquí.|Dai una stella a un piatto per salvarlo qui.|Donnez une étoile à un plat pour le retrouver ici.|星をつけた料理がここに並びます。|Dê uma estrela a um prato para guardá-lo aqui.|Gib einem Gericht einen Stern, um es hier zu speichern.|요리에 별을 누르면 여기에 저장돼요.
My cooking letters|Mis cartas de cocina|Le mie lettere dalla cucina|Mes lettres de cuisine|作って送ったお便り|Minhas cartas da cozinha|Meine Küchenbriefe|내가 보낸 요리 기록
Start a family album|Crear un álbum familiar|Crea un album di famiglia|Créer un album de famille|家族のアルバムを作る|Criar um álbum de família|Familienalbum anlegen|가족 앨범 만들기
Create album|Crear álbum|Crea album|Créer l’album|アルバムを作る|Criar álbum|Album anlegen|앨범 만들기
Email|Correo electrónico|Email|E-mail|メールアドレス|E-mail|E-Mail|이메일
Email (private)|Correo privado|Email privata|E-mail privé|メールアドレス（非公開）|E-mail privado|E-Mail (privat)|이메일(비공개)
Email verification code|Código de verificación|Codice di verifica|Code de vérification|認証コード|Código de verificação|Bestätigungscode|인증 코드
Send code|Enviar código|Invia codice|Envoyer le code|コードを送信|Enviar código|Code senden|코드 보내기
Could not send the code. Try again later.|No se pudo enviar. Inténtalo más tarde.|Invio non riuscito. Riprova più tardi.|Échec de l’envoi. Réessayez plus tard.|送信できません。後でお試しください。|Falha no envio. Tente mais tarde.|Versand fehlgeschlagen. Versuche es später.|전송 실패. 잠시 후 다시 시도하세요.
Code sent. It expires in 10 minutes.|Código enviado. Caduca en 10 minutos.|Codice inviato. Scade tra 10 minuti.|Code envoyé. Valable 10 minutes.|送信しました。10分間有効です。|Código enviado. Válido por 10 minutos.|Code gesendet. 10 Minuten gültig.|코드를 보냈어요. 10분간 유효해요.
Check your email and password.|Revisa tu correo y contraseña.|Verifica email e password.|Vérifiez votre e-mail et votre mot de passe.|メールアドレスとパスワードをご確認ください。|Confira o e-mail e a senha.|Prüfe E-Mail und Passwort.|이메일과 비밀번호를 확인하세요.
Check the code or request a new one.|Revisa el código o solicita otro.|Controlla il codice o richiedine uno nuovo.|Vérifiez le code ou demandez-en un autre.|コードを確認するか再送してください。|Confira o código ou solicite outro.|Prüfe den Code oder fordere einen neuen an.|코드를 확인하거나 다시 요청하세요.
Private login name|Usuario privado|Nome utente privato|Identifiant privé|ログイン名・非公開|Nome de usuário privado|Privater Anmeldename|로그인 이름 · 비공개
Family album name (public credit)|Nombre público del álbum familiar|Nome pubblico dell’album di famiglia|Nom public de l’album familial|家族のアルバム名・公開|Nome público do álbum de família|Öffentlicher Name des Familienalbums|가족 앨범 이름 · 공개
My family authorized me to manage this album|Mi familia me autorizó a gestionar el álbum.|La mia famiglia mi autorizza a gestire l’album.|Ma famille m’autorise à gérer cet album.|家族の許可を得て管理します。|Minha família me autorizou a gerenciar este álbum.|Meine Familie erlaubt mir, dieses Album zu verwalten.|가족에게 앨범 관리 동의를 받았습니다.
""")
)

READING.update(
    labels("""
Explore|Explorar|Esplora|Explorer|見つける|Explorar|Entdecken|탐색
Search|Buscar|Cerca|Rechercher|検索|Buscar|Suchen|검색
Surprise me|Al azar|A sorpresa|Au hasard|おまかせ|Surpreenda-me|Zufallsrezept|무작위 추천
Filters|Filtros|Filtri|Filtres|絞り込み|Filtros|Filter|필터
Clear|Borrar|Azzera|Effacer|クリア|Limpar|Zurücksetzen|초기화
Dish, ingredient, family…|Plato, ingrediente, familia…|Piatto, ingrediente, famiglia…|Plat, ingrédient, famille…|料理名、食材、家族…|Prato, ingrediente, família…|Gericht, Zutat, Familie…|요리, 재료, 가족…
Dish|Plato|Piatto|Plat|料理名|Prato|Gericht|요리
Festival|Fiesta|Festività|Fête|祝祭日|Festa|Fest|명절
Relationship|Parentesco|Parentela|Lien familial|続柄|Parentesco|Verwandtschaft|가족 관계
Region|Región|Regione|Région|地域|Região|Region|지역
Family|Familia|Famiglia|Famille|家族|Família|Familie|가족
Cook|Cocinero/a|Cuoco/a|Chef|作った人|Cozinheiro/a|Koch/Köchin|요리한 분
Showing close matches|Resultados similares|Risultati simili|Résultats proches|近い結果を表示|Resultados semelhantes|Ähnliche Treffer|비슷한 결과
No matches. Try another word?|¿Probamos otra palabra?|Proviamo un’altra parola?|Essayer un autre mot ?|別の言葉で探しますか？|Tentar outra palavra?|Ein anderes Wort versuchen?|다른 단어로 찾아볼까요?
""")
)

READING.update(
    labels("""
Read|Ver|Vedi|Voir|確認|Ver|Ansehen|보기
Mom|Mamá|Mamma|Maman|お母さん|Mãe|Mama|엄마
Dad|Papá|Papà|Papa|お父さん|Pai|Papa|아빠
Grandma|Abuela|Nonna|Mamie|おばあちゃん|Avó|Oma|할머니
Grandpa|Abuelo|Nonno|Papi|おじいちゃん|Avô|Opa|할아버지
No translation yet · showing original text|Aún sin traducción · texto original|Traduzione non disponibile · testo originale|Traduction indisponible · texte original|未翻訳のため原文を表示中|Sem tradução · texto original|Noch keine Übersetzung · Originaltext|번역이 없어 원문을 표시합니다
Couldn’t switch languages. Try again.|No se pudo cambiar el idioma. Vuelve a intentarlo.|Cambio di lingua non riuscito. Riprova.|Changement de langue impossible. Réessayez.|言語を変更できませんでした。もう一度お試しください。|Não foi possível mudar o idioma. Tente novamente.|Sprachwechsel fehlgeschlagen. Versuch es erneut.|언어를 바꾸지 못했어요. 다시 시도해 주세요.
Machine translated|Traducción automática|Traduzione automatica|Traduction automatique|機械翻訳|Tradução automática|Maschinell übersetzt|기계 번역
Copy translation request|Copiar instrucción|Copia istruzioni|Copier la consigne|翻訳指示をコピー|Copiar instruções|Übersetzungsauftrag kopieren|번역 요청 복사
Side by side|En paralelo|A confronto|Côte à côte|対訳|Lado a lado|Parallel lesen|나란히 보기
""")
)

READING.update(
    labels("""
Who is the cook to you?|¿Quién cocina para ti?|Chi cucina per te?|Qui cuisine pour toi ?|作ってくれた人は？|Quem cozinha para você?|Wer kocht für dich?|누가 만들어 주셨나요?
Choose or skip|Elegir u omitir|Scegli o salta|Choisir ou passer|選択・省略可|Escolha ou pule|Auswahl optional|선택 사항
Custom name|Otro nombre|Altro nome|Autre nom|自由入力|Outro nome|Eigene Bezeichnung|직접 입력
Show it off|¡A presumir!|Fallo vedere!|Partager ma fierté|自慢する|Mostrar ao mundo|Stolz teilen|자랑하기
See our family’s fan club|Ver el club de mi familia|Il fan club di famiglia|Voir le fan-club familial|家族のファンクラブを見る|Ver o fã-clube da família|Zum Familienfanclub|우리 가족 팬클럽 보기
View recipe|Ver receta|Vedi ricetta|Voir la recette|レシピを見る|Ver receita|Rezept ansehen|레시피 보기
""")
)

READING.update(
    labels("""
Like from|Me gusta desde|Mi piace da|J’aime depuis|いいねの地域|Curtida de|Gefällt mir aus|응원 지역
Withdraw from public totals|Retirar de los totales públicos|Ritira dai totali pubblici|Retirer des statistiques publiques|公開集計から外す|Retirar dos totais públicos|Aus öffentlicher Statistik entfernen|공개 집계에서 제외
Include this place in public fan club and poster totals|Incluir este lugar en las estadísticas públicas del club y del cartel|Includi il luogo nei dati pubblici del fan club e del poster|Inclure ce lieu dans les statistiques publiques du fan-club et de l’affiche|ファンクラブとポスターの公開集計にこの地域を含める|Incluir este local nas estatísticas públicas do fã-clube e do cartaz|Diesen Ort in öffentliche Fanclub- und Posterstatistiken aufnehmen|팬클럽 및 포스터 공개 통계에 이 지역 포함
For a successful recreation, include the country or region in public fan club and poster totals|Si sale bien, incluir el país o región en los totales públicos del club y del cartel|Se riesce, includi il Paese o la regione nelle statistiche pubbliche del fan club e del poster|En cas de réussite, inclure le pays ou la région dans les statistiques publiques du fan-club et de l’affiche|再現できた場合、国・地域をファンクラブとポスターの公開集計に含める|Se conseguir, incluir país ou região nas estatísticas públicas do fã-clube e do cartaz|Bei Erfolg Land oder Region in öffentliche Fanclub- und Posterstatistiken aufnehmen|성공 시 팬클럽 및 포스터 공개 통계에 국가 또는 지역 포함
Families from|Familias de|Famiglie di|Familles de|家族のルーツ|Famílias de|Familien aus|가족의 뿌리
Family roots|Raíces familiares|Radici familiari|Racines familiales|家族のルーツ|Raízes da família|Familienwurzeln|가족의 뿌리
Recipes from families in these places|Recetas de familias de estos lugares|Ricette delle famiglie di queste zone|Recettes de familles de ces régions|この地域の家庭から届いたレシピ|Receitas de famílias dessas regiões|Rezepte von Familien aus diesen Regionen|이 지역 가족들의 레시피
About family roots|Sobre las raíces familiares|Le radici familiari|Les racines familiales|ルーツについて|Sobre as raízes familiares|Über Familienwurzeln|가족의 뿌리란
Recipe highlights|Lo especial|Punti forti|Les petits plus|こだわり|Destaques|Besonderheiten|요리 포인트
The trick!|¡El truco!|Il trucco!|Le truc !|ここがコツ！|O truque!|Der Trick!|비법!
Poster language|Idioma del cartel|Lingua del poster|Langue de l’affiche|ポスターの言語|Idioma do cartaz|Postersprache|포스터 언어
Send to family|Enviar a mi familia|Invia alla famiglia|Envoyer à mes proches|家族に送る|Enviar à família|An Familie senden|가족에게 보내기
Copy link|Copiar enlace|Copia link|Copier le lien|リンクをコピー|Copiar link|Link kopieren|링크 복사
Names|Tratamiento|Appellativi|Appellations|呼び方|Tratamento|Anrede|호칭
Save HD poster|Guardar póster HD|Salva poster HD|Enregistrer l’affiche HD|高画質で保存|Salvar pôster HD|HD-Poster speichern|고화질 포스터 저장
Save HD image ↓|Guardar imagen HD ↓|Salva immagine HD ↓|Enregistrer l’image HD ↓|高画質で保存 ↓|Salvar imagem HD ↓|HD-Bild speichern ↓|고화질 이미지 저장 ↓
""")
)

READING.update(
    labels("""
Import your cooking notes|Importar tu experiencia|Importa i tuoi appunti|Importer vos notes de cuisine|作ってみた記録を取り込む|Importar suas anotações|Kochnotizen importieren|요리 기록 가져오기
Organize with your AI|Organiza con tu IA|Organizza con la tua IA|Avec votre IA|自分のAIで整理|Organize com sua IA|Mit deiner KI ordnen|내 AI로 정리
Copy prompt and recipe|Copiar instrucciones y receta|Copia istruzioni e ricetta|Copier la consigne et la recette|指示とレシピをコピー|Copiar instruções e receita|Anleitung und Rezept kopieren|지시문과 레시피 복사
View prompt|Ver instrucciones|Vedi istruzioni|Voir la consigne|指示を見る|Ver instruções|Anleitung ansehen|지시문 보기
Preview|Vista previa|Anteprima|Aperçu|プレビュー|Prévia|Vorschau|미리보기
Or upload a file|O sube un archivo|Oppure carica un file|Ou importer un fichier|またはファイルを選択|Ou envie um arquivo|Oder Datei hochladen|또는 파일 업로드
Edit or add details|Editar o añadir detalles|Modifica o integra|Modifier ou compléter|編集・追記|Editar ou complementar|Bearbeiten oder ergänzen|수정 또는 추가
Kitchen notes · optional|Notas · opcional|Note · facoltative|Notes · facultatif|調理メモ・任意|Notas · opcional|Küchennotizen · optional|조리 메모 · 선택
Where I found ingredients|Dónde compré los ingredientes|Dove ho trovato gli ingredienti|Où j’ai trouvé les ingrédients|材料の入手先|Onde encontrei os ingredientes|Woher ich die Zutaten habe|재료 구입처
Substitutions|Sustituciones|Sostituzioni|Substitutions|代用した材料|Substituições|Ersatzzutaten|대체 재료
How it turned out|Resultado|Risultato|Résultat|仕上がり|Resultado|Ergebnis|실제 결과
What went wrong|Dificultades|Difficoltà|Difficultés|困ったこと|Dificuldades|Schwierigkeiten|어려웠던 점
Compare with original|Comparar con el original|Confronta con l’originale|Comparer à l’original|元のレシピと比較|Comparar com o original|Mit dem Original vergleichen|원본과 비교
Original yield|Cantidad original|Resa originale|Quantité initiale|元の分量|Rendimento original|Originalmenge|원래 분량
Actual yield|Cantidad final|Resa effettiva|Quantité obtenue|実際の分量|Rendimento real|Tatsächliche Menge|실제 분량
Both yields use the same portion size|Las raciones tienen el mismo tamaño|Le porzioni hanno le stesse dimensioni|Les portions ont la même taille|一人分の量は同じです|As porções são do mesmo tamanho|Beide haben gleich große Portionen|1인분 기준이 같아요
Change|Cambio|Modifica|Modification|変更|Alteração|Änderung|변경
Amount|Cantidad|Quantità|Quantité|分量|Quantidade|Menge|분량
Replacement|Sustitución|Sostituzione|Remplacement|代用|Substituição|Ersetzt|대체
Removed|Quitado|Rimosso|Retiré|使わなかった材料|Removido|Weggelassen|제외
Added|Añadido|Aggiunto|Ajouté|追加|Adicionado|Hinzugefügt|추가
Actual|Usado|Usato|Utilisé|実際|Usado|Verwendet|실제
Actual ingredient|Ingrediente usado|Ingrediente usato|Ingrédient utilisé|使った材料|Ingrediente usado|Verwendete Zutat|사용 재료
Actual amount|Cantidad usada|Quantità usata|Quantité utilisée|使った量|Quantidade usada|Verwendete Menge|사용량
Unit|Unidad|Unità|Unité|単位|Unidade|Einheit|단위
Reason|Motivo|Motivo|Raison|変更理由|Motivo|Grund|변경 이유
Clear row|Borrar fila|Cancella riga|Vider la ligne|行をクリア|Limpar linha|Zeile leeren|행 지우기
Another change|Otro cambio|Altra modifica|Autre modification|変更を追加|Outra alteração|Weitere Änderung|변경 추가
More per portion|Más por ración|In più per porzione|En plus par portion|一人分の増加|A mais por porção|Mehr pro Portion|1인분당 증가
Less per portion|Menos por ración|In meno per porzione|En moins par portion|一人分の減少|A menos por porção|Weniger pro Portion|1인분당 감소
Same proportion|Misma proporción|Stessa proporzione|Même proportion|同じ割合|Mesma proporção|Gleiches Verhältnis|같은 비율
""")
)

READING.update(
    labels("""
Brag about your family!|¡Presume de tu familia!|Vantati della tua famiglia!|Vante les talents de ta famille !|家族の自慢、思いっきりどうぞ！|Mostre seu orgulho pela família!|Gib mit deiner Familie an!|우리 가족 자랑, 마음껏 해 봐요!
My mom packs more meat into a dumpling than anyone in the world!|¡Nadie en el mundo pone tanta carne en un dumpling como mi mamá!|Nessuno al mondo mette più carne nei ravioli di mia mamma!|Personne au monde ne met autant de viande dans ses raviolis que ma mère !|うちのお母さんの餃子は、お肉のぎっしり度が世界一！|Ninguém no mundo põe tanta carne nos bolinhos quanto a minha mãe!|Niemand auf der Welt packt so viel Fleisch in Teigtaschen wie meine Mama!|우리 엄마 만두는 고기가 꽉 찬 정도로 세계 1등이에요!
Please set modesty aside!!!|¡¡¡Hoy nada de modestia!!!|Oggi niente modestia!!!|Un peu moins de modestie !!!|謙遜はちょっとお休み！！！|Hoje, nada de modéstia!!!|Bescheidenheit hat heute frei!!!|겸손은 잠시 내려놔요!!!
!|!|!|!|！|!|!|!
Hide exclamation hint|Ocultar exclamación|Nascondi punto esclamativo|Masquer le point d’exclamation|感嘆符を隠す|Ocultar exclamação|Ausrufezeichen ausblenden|느낌표 숨기기
Add exclamation mark|Añadir signos de exclamación|Aggiungi punto esclamativo|Ajouter un point d’exclamation|感嘆符を付ける|Adicionar exclamação|Ausrufezeichen einfügen|느낌표 넣기
""")
)

READING.update(
    labels("""
Your like traveled about {} km!|¡Tu «me gusta» recorrió unos {} km!|Il tuo «mi piace» ha percorso circa {} km!|Ton « j’aime » a parcouru environ {} km !|あなたの「いいね」は約{}kmの旅をしたよ！|Sua curtida viajou cerca de {} km!|Dein Like ist rund {} km gereist!|좋아요가 약 {}km를 건너왔어요!
The cook might just go for seconds!|¡Igual hoy quien cocina repite de la alegría!|Che gioia, magari chi cucina farà il bis!|De quoi donner au chef envie de se resservir !|うれしくて、ご飯をもう一杯食べちゃうかも！|Quem cozinhou pode até repetir de alegria!|Vor Freude gibt’s vielleicht einen Nachschlag!|기뻐서 밥 한 공기 더 드실지도 몰라요!
Family country or region · public|País o región de la familia · público|Paese o territorio della famiglia · pubblico|Pays ou territoire de la famille · public|家族の国・地域（公開）|País ou região da família · público|Land oder Gebiet der Familie · öffentlich|가족이 사는 국가 또는 지역 · 공개
Province or state · optional, public|Provincia o estado · opcional, público|Provincia o stato · facoltativo, pubblico|Province ou État · facultatif, public|都道府県・州（任意・公開）|Estado ou província · opcional, público|Bundesland oder Provinz · optional, öffentlich|시도 또는 주 · 선택, 공개
Add family location|Añadir ubicación familiar|Aggiungi luogo di famiglia|Ajouter le lieu de résidence|家族の地域を追加|Adicionar região da família|Familienort ergänzen|가족 지역 추가
Like with location|Me gusta con mi región|Mi piace con la mia zona|Aimer avec ma région|地域を添えていいね|Curtir com minha região|Mit Region liken|지역과 함께 좋아요
Could not confirm. Refresh and try again.|No se pudo confirmar. Actualiza e inténtalo de nuevo.|Conferma non riuscita. Ricarica e riprova.|Confirmation impossible. Actualisez et réessayez.|確認できませんでした。再読み込みしてお試しください。|Sem confirmação. Atualize e tente de novo.|Bestätigung fehlgeschlagen. Neu laden und erneut versuchen.|확인하지 못했어요. 새로고침 후 다시 시도해 주세요.
""")
)

READING.update(
    labels("""
Cook with AI|Cocina con IA|Cucina con IA|Cuisiner avec l’IA|AIと作る|Cozinhe com IA|Mit KI kochen|AI와 요리하기
Copy and paste into your AI chat|Copia y pega en tu chat de IA|Copia e incolla nella chat IA|Copiez et collez dans votre chat IA|コピーしてAIチャットに貼り付ける|Copie e cole no chat de IA|Kopieren und in den KI-Chat einfügen|복사해서 AI 채팅에 붙여 넣으세요
""")
)

READING.update(
    labels("""
Family memories|Recuerdos familiares|Ricordi di famiglia|Souvenirs de famille|家族の思い出|Memórias de família|Familienerinnerungen|가족의 추억
A family story|Una historia familiar|Una storia di famiglia|Une histoire de famille|わが家の物語|Uma história de família|Eine Familiengeschichte|우리 가족 이야기
The first time I tasted it|La primera vez que lo probé|Il primo assaggio|La première fois que j’y ai goûté|初めて食べたとき|A primeira vez que provei|Als ich es zum ersten Mal probierte|처음 먹어 본 날
Why it stayed with me|Por qué lo recuerdo|Perché me lo ricordo|Pourquoi je m’en souviens|忘れられない理由|Por que ficou na memória|Warum es mir in Erinnerung blieb|기억에 남는 이유
After our conversation|Después de hablar|Dopo la chiacchierata|Après notre conversation|話を聞いて感じたこと|Depois da nossa conversa|Nach unserem Gespräch|이야기를 나누고 나서
Report or request withdrawal|Denunciar o solicitar la retirada|Segnala o chiedi la rimozione|Signaler ou demander le retrait|通報・削除依頼|Denunciar ou pedir remoção|Melden oder Entfernung beantragen|신고 또는 삭제 요청
Submit privately|Enviar en privado|Invia in privato|Envoyer en privé|非公開で送信|Enviar em privado|Vertraulich senden|비공개로 제출
Tell maintainers what needs attention. Omit private details.|Indica el problema sin dar datos privados.|Descrivi il problema senza dati privati.|Décrivez le problème sans données privées.|個人情報を含めずに問題をお知らせください。|Descreva o problema sem dados pessoais.|Beschreibe das Problem ohne private Angaben.|개인정보를 빼고 문제를 알려 주세요.
Share this page ↗|Compartir esta página ↗|Condividi questa pagina ↗|Partager cette page ↗|このページを共有 ↗|Compartilhar esta página ↗|Diese Seite teilen ↗|이 페이지 공유 ↗
Terms & privacy|Condiciones y privacidad|Termini e privacy|Conditions et confidentialité|規約とプライバシー|Termos e privacidade|Bedingungen und Datenschutz|약관 및 개인정보
Add or review translations|Gestionar traducciones|Gestisci traduzioni|Gérer les traductions|翻訳の管理|Gerenciar traduções|Übersetzungen verwalten|번역 관리
Translate into|Traducir a|Traduci in|Traduire en|翻訳先|Traduzir para|Übersetzen in|번역할 언어
Save translations|Guardar traducciones|Salva traduzioni|Enregistrer les traductions|翻訳を保存|Salvar traduções|Übersetzungen speichern|번역 저장
Remove translation|Quitar traducción|Rimuovi traduzione|Retirer la traduction|翻訳を取り下げる|Retirar tradução|Übersetzung entfernen|번역 삭제
Other languages|Otros idiomas|Altre lingue|Autres langues|その他の言語|Outros idiomas|Weitere Sprachen|다른 언어
""")
)

READING.update(
    labels("""
Make this page travel|Que llegue a más familias|Per le famiglie lontane|Pour les familles au loin|遠くの家族にも届けよう|Para as famílias distantes|Für Familien in der Ferne|멀리 있는 가족도 읽을 수 있게
Saved|Guardado|Salvato|Enregistré|保存済み|Salvo|Gespeichert|저장됨
Choose languages and copy the prompt into your AI.|Elige idiomas y pega la instrucción en tu IA.|Scegli le lingue e incolla le istruzioni nella tua IA.|Choisissez les langues et copiez la consigne dans votre IA.|言語を選んでお使いのAIに指示を貼り付けてください。|Escolha os idiomas e cole as instruções na sua IA.|Wähle die Sprachen und kopiere die Anweisung in deine KI.|언어를 선택한 뒤 AI에 지시문을 붙여 넣으세요.
Required|Obligatorio|Obbligatorio|Obligatoire|必須|Obrigatório|Erforderlich|필수
e.g. Thai, Arabic|p. ej., tailandés, árabe|es. thailandese, arabo|p. ex. thaï, arabe|例：タイ語、アラビア語|ex. tailandês, árabe|z. B. Thai, Arabisch|예: 태국어, 아랍어
Paste the full reply|Pega toda la respuesta|Incolla la risposta completa|Collez la réponse complète|回答をすべて貼り付ける|Cole a resposta inteira|Ganze Antwort einfügen|답변 전체 붙여넣기
Could not read the translation. Try again or paste it.|No se pudo leer la traducción. Vuelve a intentarlo o pégala.|Impossibile leggere la traduzione. Riprova o incollala.|Impossible de lire la traduction. Réessayez ou collez-la.|翻訳を読み込めませんでした。再試行するか、貼り付けてください。|Não foi possível ler a tradução. Tente novamente ou cole o texto.|Die Übersetzung konnte nicht gelesen werden. Versuch es erneut oder füge den Text ein.|번역을 읽을 수 없어요. 다시 시도하거나 직접 붙여넣어 주세요.
Reading file…|Leyendo archivo…|Lettura del file…|Lecture du fichier…|ファイルを読み込み中…|Lendo arquivo…|Datei wird gelesen…|파일 읽는 중…
Or upload a translation (up to 500 KB)|O sube una traducción (hasta 500 KB)|O carica una traduzione (max 500 KB)|Ou importez une traduction (500 Ko max.)|または翻訳ファイルを選択（500 KBまで）|Ou envie uma tradução (até 500 KB)|Oder Übersetzung hochladen (bis 500 KB)|또는 번역 파일 업로드 (최대 500 KB)
Choose a text file up to 500 KB.|Elige un archivo de texto de hasta 500 KB.|Scegli un file di testo fino a 500 KB.|Choisissez un fichier texte de 500 Ko maximum.|500 KB以内のテキストファイルを選択してください。|Escolha um arquivo de texto de até 500 KB.|Wähle eine Textdatei bis 500 KB.|500 KB 이하의 텍스트 파일을 선택하세요.
AI estimate|Estimación de IA|Stima IA|Estimation IA|AI推定|Estimativa de IA|KI-Schätzung|AI 추정
Measurement photo|Foto de la medida|Foto della misura|Photo de la mesure|分量の写真|Foto da medida|Mengenfoto|계량 사진
Tools and conditions|Utensilios y condiciones|Utensili e condizioni|Ustensiles et conditions|道具と条件|Utensílios e condições|Hilfsmittel und Bedingungen|도구 및 조건
Festival or topic|Fiesta o tema|Festa o tema|Fête ou thème|行事・テーマ|Festa ou tema|Fest oder Thema|명절 또는 주제
Translate|Traducir|Traduci|Traduire|翻訳|Traduzir|Übersetzen|번역
Copied · paste into a new chat|Copiado · pega en un chat nuevo|Copiato · incolla in una nuova chat|Copié · collez dans un nouveau chat|コピー済み · 新しいチャットに貼り付け|Copiado · cole em um novo chat|Kopiert · in neuen Chat einfügen|복사됨 · 새 채팅에 붙여넣기
Selected · copy now|Seleccionado · copia ahora|Selezionato · copia ora|Sélectionné · copiez maintenant|選択済み · コピーしてください|Selecionado · copie agora|Ausgewählt · jetzt kopieren|선택됨 · 복사하세요
""")
)

READING.update(
    labels("""
Recipe alignment · optional|Bando de la receta · opcional|Schieramento della ricetta · facoltativo|Camp de la recette · facultatif|レシピの属性（任意）|Lado da receita · opcional|Rezeptgesinnung · optional|레시피 성향 · 선택
Recipe alignment|Bando de la receta|Schieramento della ricetta|Camp de la recette|レシピの属性|Lado da receita|Rezeptgesinnung|레시피 성향
Public recipe alignments|Bandos de las recetas públicas|Schieramenti delle ricette pubbliche|Camps des recettes publiques|公開レシピの属性|Lados das receitas públicas|Gesinnung öffentlicher Rezepte|공개 레시피 성향
Good|Bien|Bene|Bien|善|Bem|Gut|선
Evil|Mal|Male|Mal|悪|Mal|Böse|악
Neutral|Neutral|Neutrale|Neutre|中立|Neutro|Neutral|중립
I want the whole world to taste this.|Quiero que todo el mundo lo pruebe.|Voglio che tutto il mondo lo assaggi.|Je veux que le monde entier y goûte.|世界中の人に食べてほしい。|Quero que o mundo todo prove isto.|Das soll die ganze Welt probieren.|온 세상 사람이 다 먹어 봤으면 좋겠다.
I want the whole world to know what I had to eat.|Quiero que todo el mundo sepa lo que me tocó comer.|Voglio che tutto il mondo sappia cosa mi è toccato mangiare.|Je veux que le monde entier sache ce que j’ai dû manger.|何を食べさせられたか世界中に知ってほしい。|Quero que o mundo todo saiba o que tive de comer.|Die ganze Welt soll wissen, was ich essen musste.|내가 뭘 먹었는지 온 세상이 알았으면 좋겠다.
I have no idea what they’re doing, but they look very confident.|No sé qué hace, pero se le ve con mucha confianza.|Non so cosa stia facendo, ma sembra avere tutto sotto controllo.|Je ne comprends rien à ce qui se passe, mais quelle assurance !|何をしているか不明だけど自信満々だ。|Não sei o que está fazendo, mas parece ter muita confiança.|Keine Ahnung, was da passiert, aber so viel Selbstvertrauen!|뭘 하는지는 모르겠지만 자신감은 넘쳐 보인다.
A family recipe worth passing down.|Una receta familiar para transmitir.|Una ricetta di famiglia da tramandare.|Une recette de famille à transmettre.|受け継ぎたい家族のレシピです。|Uma receita de família para passar adiante.|Ein Familienrezept zum Weitergeben.|물려줄 만한 가족 레시피입니다.
A family recipe worth keeping on record.|Una receta familiar para dejar constancia.|Una ricetta di famiglia da mettere agli atti.|Une recette de famille à verser au dossier.|証拠として残したい家族のレシピです。|Uma receita de família para guardar como prova.|Ein Familienrezept für die Beweisakte.|증거로 남길 만한 가족 레시피입니다.
A family recipe worth studying.|Una receta familiar digna de estudio.|Una ricetta di famiglia da studiare.|Une recette de famille qui mérite une étude.|研究に値する家族のレシピです。|Uma receita de família digna de estudo.|Ein erforschenswertes Familienrezept.|연구할 만한 가족 레시피입니다.
Mother’s Day|Día de la Madre|Festa della mamma|Fête des mères|母の日|Dia das Mães|Muttertag|어버이날 · 엄마
Father’s Day|Día del Padre|Festa del papà|Fête des pères|父の日|Dia dos Pais|Vatertag|어버이날 · 아빠
Good Dad Recipes|Recetas de papá · Bien|Ricette di papà · Bene|Recettes de papa · Bien|父のレシピ・善|Receitas do pai · Bem|Papas Rezepte · Gut|아빠 레시피 · 선
Evil Dad Recipes|Recetas de papá · Mal|Ricette di papà · Male|Recettes de papa · Mal|父のレシピ・悪|Receitas do pai · Mal|Papas Rezepte · Böse|아빠 레시피 · 악
Neutral Dad Recipes|Recetas de papá · Neutral|Ricette di papà · Neutrale|Recettes de papa · Neutre|父のレシピ・中立|Receitas do pai · Neutro|Papas Rezepte · Neutral|아빠 레시피 · 중립
Good Mom Recipes|Recetas de mamá · Bien|Ricette di mamma · Bene|Recettes de maman · Bien|母のレシピ・善|Receitas da mãe · Bem|Mamas Rezepte · Gut|엄마 레시피 · 선
Evil Mom Recipes|Recetas de mamá · Mal|Ricette di mamma · Male|Recettes de maman · Mal|母のレシピ・悪|Receitas da mãe · Mal|Mamas Rezepte · Böse|엄마 레시피 · 악
Neutral Mom Recipes|Recetas de mamá · Neutral|Ricette di mamma · Neutrale|Recettes de maman · Neutre|母のレシピ・中立|Receitas da mãe · Neutro|Mamas Rezepte · Neutral|엄마 레시피 · 중립
I agree with this call|Estoy de acuerdo|Concordo|Je suis d’accord|この判定に賛成|Concordo|Ich stimme zu|이 판정에 동의해요
Undo agreement|Retirar mi acuerdo|Ritira consenso|Retirer mon accord|賛成を取り消す|Retirar apoio|Zustimmung zurücknehmen|동의 취소
agree|de acuerdo|concordi|d’accord|人が賛成|de acordo|dafür|명 동의
Save choice|Guardar|Salva|Enregistrer|保存|Salvar|Speichern|저장
Changing alignment clears agreement with the old choice.|Cambiar de bando borra los apoyos anteriores.|Cambiare schieramento cancella i consensi precedenti.|Changer de camp efface les accords précédents.|属性を変えると以前の賛成が消えます。|Mudar de lado apaga os apoios anteriores.|Ein Wechsel löscht bisherige Zustimmungen.|성향을 바꾸면 이전 동의가 삭제됩니다.
The classification changed. Refresh to review.|El bando ha cambiado. Actualiza la página.|Schieramento cambiato. Ricarica la pagina.|Le camp a changé. Actualisez la page.|属性が変わりました。再読み込みしてください。|O lado mudou. Atualize a página.|Zuordnung geändert. Seite neu laden.|성향이 변경됐습니다. 새로고침해 주세요.
""")
)

READING.update(
    labels("""
Hide ingredients on home|Ocultar ingredientes en inicio|Nascondi ingredienti nella home|Masquer des ingrédients à l’accueil|ホームで非表示にする食材|Ocultar ingredientes no início|Zutaten auf der Startseite ausblenden|홈에서 식재료 숨기기
Separate with commas. Clear to reset.|Separa con comas. Borra para restablecer.|Separa con virgole. Cancella per ripristinare.|Séparez par des virgules. Effacez pour réinitialiser.|カンマで区切り、空欄で解除|Separe com vírgulas. Apague para redefinir.|Mit Kommas trennen. Zum Zurücksetzen leeren.|쉼표로 구분하고 비우면 해제됩니다.
e.g. cilantro, beef|p. ej. cilantro, carne de res|es. coriandolo, manzo|ex. coriandre, bœuf|例：パクチー、牛肉|ex. coentro, carne bovina|z. B. Koriander, Rindfleisch|예: 고수, 소고기
Only your home feed. Not an allergy safeguard.|Solo afecta a tu inicio. No protege frente a alergias.|Solo per la tua home. Non protegge dalle allergie.|Uniquement pour votre accueil. Ne protège pas des allergies.|自分のホームのみ。アレルギー対策には使えません。|Só na sua página inicial. Não protege contra alergias.|Nur für deine Startseite. Kein Allergieschutz.|내 홈에만 적용되며 알레르기 예방용이 아닙니다.
Enter up to 20 ingredients, 50 characters each.|Hasta 20 ingredientes de 50 caracteres cada uno.|Massimo 20 ingredienti di 50 caratteri ciascuno.|20 ingrédients maximum, 50 caractères chacun.|20品まで、各50文字以内。|Até 20 ingredientes de 50 caracteres cada.|Maximal 20 Zutaten mit je 50 Zeichen.|최대 20개, 각각 50자 이내입니다.
Recipes using human tissue cannot be saved, even privately.|No se pueden guardar recetas con tejido humano, ni en privado.|Non si possono salvare ricette con tessuti umani, nemmeno in privato.|Les recettes utilisant des tissus humains sont interdites même en privé.|人体組織を使うレシピは非公開でも保存できません。|Receitas com tecido humano não podem ser salvas, nem em privado.|Rezepte mit menschlichem Gewebe können auch privat nicht gespeichert werden.|인체 조직을 쓴 레시피는 비공개로도 저장할 수 없습니다.
Mama’s Recipe does not publish recipes using cat or dog meat. You can keep this recipe private.|Mama’s Recipe no publica recetas con carne de gato o perro. Puedes guardarla en privado.|Mama’s Recipe non pubblica ricette con carne di gatto o cane. Puoi tenerle private.|Mama’s Recipe ne publie pas de recettes à base de viande de chat ou de chien. Vous pouvez garder cette recette privée.|猫肉・犬肉を使うレシピは公開できません。非公開で保存できます。|O Mama’s Recipe não publica receitas com carne de gato ou cachorro. Pode guardar em privado.|Mama’s Recipe veröffentlicht keine Rezepte mit Katzen- oder Hundefleisch. Du kannst das Rezept privat behalten.|고양이나 개의 고기를 사용한 레시피는 공개할 수 없습니다. 비공개로 보관할 수 있습니다.
An ingredient name could mean several things.|Un ingrediente tiene varios significados.|Un nome può indicare più ingredienti.|Un nom peut désigner plusieurs ingrédients.|複数の意味がある材料名です。|Um nome pode indicar vários ingredientes.|Eine Zutat ist mehrdeutig benannt.|여러 뜻이 있는 재료 이름이에요.
Check the ingredients in the translation.|Revisa los ingredientes traducidos.|Controlla gli ingredienti tradotti.|Vérifiez la traduction des ingrédients.|翻訳した食材を確認してください。|Verifique os ingredientes traduzidos.|Prüfe die übersetzten Zutaten.|번역된 재료를 확인해 주세요.
Recreations cannot use cat or dog meat.|No se admiten versiones con carne de gato o perro.|Le versioni non possono usare carne di gatto o cane.|Les essais ne peuvent pas utiliser de viande de chat ou de chien.|再現記録に猫肉・犬肉は使用できません。|Não se aceitam versões com carne de gato ou cachorro.|Keine Nachkochberichte mit Katzen- oder Hundefleisch.|재현 기록에 고양이 고기나 개고기는 사용할 수 없습니다.
""")
)

READING.update(
    labels("""
This submission did not pass the community safety check. Please review it.|Revisa el contenido. No ha pasado el control de seguridad.|Controlla il contenuto. Non ha superato la verifica di sicurezza.|Ce contenu n’a pas passé le contrôle de sécurité. Veuillez le vérifier.|安全確認を通過できませんでした。内容をご確認ください。|Revise o conteúdo. Não passou na verificação de segurança.|Bitte prüfe den Beitrag. Die Sicherheitsprüfung war nicht erfolgreich.|안전 검사를 통과하지 못했어요. 내용을 확인해 주세요.
A maintainer needs to check the context.|El equipo debe comprobar el contexto.|Il team deve verificare il contesto.|L’équipe doit vérifier le contexte.|運営が文脈を確認します。|A equipe precisa verificar o contexto.|Das Team prüft den Kontext.|운영진이 맥락을 확인해야 합니다.
This photo cannot be saved. Choose another.|No se puede guardar esta foto. Elige otra.|Questa foto non può essere salvata. Scegline un’altra.|Impossible d’enregistrer cette photo. Choisissez-en une autre.|この写真は保存できません。別の写真を選んでください。|Não é possível salvar esta foto. Escolha outra.|Dieses Foto kann nicht gespeichert werden. Wähle ein anderes.|이 사진은 저장할 수 없습니다. 다른 사진을 선택해 주세요.
""")
)

# Each count is a complete phrase. Keep numerals and counters together in CJK.
READING.update(
    labels("""
Family honors|Orgullo familiar|Orgoglio di famiglia|Fierté de famille|わが家の自慢|Orgulho da família|Familienstolz|우리 집 자랑
See the recipe|Ver receta|Vedi la ricetta|Voir la recette|レシピを見る|Ver receita|Zum Rezept|레시피 보기
Read their letter|Leer su carta|Leggi la lettera|Lire leur lettre|手紙を読む|Ler a carta|Brief lesen|편지 읽기
Your dish made it to another table.|¡Tu plato llegó a otra mesa!|Il tuo piatto è arrivato su un’altra tavola!|Votre plat a rejoint une autre table !|よその食卓にもこの一品が！|Seu prato chegou a outra mesa!|Euer Gericht steht jetzt auch auf einem anderen Tisch!|다른 집 식탁에도 이 요리가 올랐어요!
Show the cook! Someone left a Star.|¡Avísale a quien cocinó! ¡Nos dieron una estrella!|Dillo a chi ha cucinato! È arrivata una stella!|Vite, dites-le en cuisine ! Une étoile !|作った人に知らせよう！星が届いたよ！|Avise quem cozinhou! Ganhamos uma estrela!|Sag in der Küche Bescheid! Ein Stern für euch!|요리한 분께 알려 드려요! 별이 도착했어요!
Read your words of pride to the cook.|Léele tu elogio a quien cocinó.|Leggi il tuo elogio a chi ha cucinato.|Lisez votre compliment à la personne qui a cuisiné.|自慢のひと言を作った人に読んであげよう。|Leia seu elogio para quem cozinhou.|Lies dein Lob der Person vor, die gekocht hat.|요리한 분께 자랑 글을 읽어 드려요.
Look! Another family made it too!|¡Mira! ¡Otra familia también lo preparó!|Guarda! L’ha fatto anche un’altra famiglia!|Regardez ! Une autre famille l’a préparé !|見て！ほかの家でも作ってくれたよ！|Olha! Outra família também fez!|Schau mal! Eine andere Familie hat es nachgekocht!|다른 집에서도 만들어 봤대요!
{n} Star|{n} estrella|{n} stella|{n} étoile|星{n}個|{n} estrela|{n} Stern|별 {n}개
{n} Stars|{n} estrellas|{n} stelle|{n} étoiles|星{n}個|{n} estrelas|{n} Sterne|별 {n}개
{n} successful recreation|{n} preparación con éxito|{n} prova riuscita|{n} recette reproduite avec succès|再現成功{n}回|{n} reprodução bem-sucedida|{n} Mal gelungen|재현 성공 {n}회
{n} successful recreations|{n} preparaciones con éxito|{n} prove riuscite|{n} réalisations réussies|再現成功{n}回|{n} reproduções bem-sucedidas|{n} Mal gelungen|재현 성공 {n}회
{n} country or territory|{n} país o territorio|{n} paese o territorio|{n} pays ou territoire|{n}の国・地域|{n} país ou território|{n} Land oder Gebiet|{n}개 국가·지역
{n} countries or territories|{n} países o territorios|{n} paesi o territori|{n} pays ou territoires|{n}の国・地域|{n} países ou territórios|{n} Länder oder Gebiete|{n}개 국가·지역
Mum, you’re my cover story!|¡Mamá, hoy sales en portada!|Mamma, oggi sei in copertina!|Maman, tu fais la une !|お母さん、今日は表紙を飾ってね！|Mãe, hoje você é capa!|Mama, du bist meine Titelstory!|엄마, 오늘 표지 모델은 엄마야!
Meet the cooks I get to call family.|¡Mira cómo cocina mi familia!|Guarda come cucina la mia famiglia!|Regardez comme on cuisine chez moi !|うちの自慢の料理人たちを見て！|Olha como a minha família cozinha!|Schaut mal, wie gut meine Familie kocht!|우리 집 요리 솜씨 좀 보세요!
From our family to yours.|De nuestra familia a la tuya.|Dalla nostra famiglia alla tua.|De notre famille à la vôtre.|わが家から、あなたの食卓へ。|Da nossa família para a sua.|Von unserer Familie für eure.|우리 집에서 여러분의 식탁으로.
I’ll hold the microphone. You’re the star.|Yo llevo el micro. Tú eres la estrella.|Io tengo il microfono. La star sei tu.|Je tiens le micro. La vedette, c’est toi.|マイクは任せて。主役はお母さん！|Eu seguro o microfone. A estrela é você.|Ich halte das Mikro. Du bist der Star.|마이크는 내가 잡을게. 주인공은 엄마야!
Let’s each interview our family. Who gets the first laugh?|¡Entrevistemos a nuestras familias! ¿Quién consigue la primera risa?|Intervistiamo le nostre famiglie. Chi strappa la prima risata?|Interviewons nos familles. Qui fera rire en premier ?|お互いの家族に取材しよう。先に笑わせるのはどっち？|Vamos entrevistar nossas famílias. Quem arranca a primeira risada?|Wir interviewen unsere Familien. Wer bringt sie zuerst zum Lachen?|각자 가족을 인터뷰해 보자. 누가 먼저 웃길까?
Enjoy the story for free. Try it and write back to the cook.|Lee la historia gratis. ¡Prueba la receta y escribe a quien la preparó!|Leggi la storia gratis. Prova la ricetta e scrivi a chi ha cucinato!|Découvrez gratuitement l’histoire. Essayez la recette et envoyez un petit mot en cuisine !|物語は無料で読めます。作ったら、教えてくれた人にお便りを！|Leia a história grátis. Experimente e escreva para quem cozinhou!|Lies die Geschichte kostenlos. Koch das Gericht nach und schreib der Familie!|이야기를 무료로 읽고 직접 만들어 본 뒤 요리한 분께 편지를 보내세요!
Make an invitation|Crear invitación|Crea invito|Créer une invitation|招待状を作る|Criar convite|Einladung gestalten|초대장 만들기
Make a family card|Crear tarjeta familiar|Crea cartolina di famiglia|Créer une carte de famille|家族カードを作る|Criar cartão da família|Familienkarte erstellen|가족 카드 만들기
Make a recipe card|Crear tarjeta de receta|Crea scheda ricetta|Créer une fiche recette|レシピカードを作る|Criar cartão da receita|Rezeptkarte erstellen|레시피 카드 만들기
Share link ↗|Compartir enlace ↗|Condividi link ↗|Partager le lien ↗|リンクを共有 ↗|Compartilhar link ↗|Link teilen ↗|링크 공유 ↗
Share image ↗|Compartir imagen ↗|Condividi immagine ↗|Partager l’image ↗|画像を共有 ↗|Compartilhar imagem ↗|Bild teilen ↗|이미지 공유 ↗
Card preview|Vista previa|Anteprima|Aperçu de la carte|カードのプレビュー|Prévia do cartão|Kartenvorschau|카드 미리보기
Save image ↓|Guardar imagen ↓|Salva immagine ↓|Enregistrer l’image ↓|画像を保存 ↓|Salvar imagem ↓|Bild speichern ↓|이미지 저장 ↓
You can also press and hold to save.|También puedes mantener pulsada la imagen para guardarla.|Puoi anche tenere premuta l’immagine per salvarla.|Un appui long permet aussi d’enregistrer l’image.|長押しでも保存できます。|Você também pode tocar e segurar para salvar.|Zum Speichern kannst du das Bild auch gedrückt halten.|길게 눌러 저장할 수도 있어요.
Local previews have no public QR code.|La vista local no incluye un QR público.|L’anteprima locale non ha un QR pubblico.|L’aperçu local n’a pas de QR code public.|ローカルプレビューには公開用QRコードがありません。|A prévia local não tem QR público.|Die lokale Vorschau enthält keinen öffentlichen QR-Code.|로컬 미리보기에는 공개 QR 코드가 없어요.
Saved copies remain after withdrawal.|Las copias guardadas no se pueden retirar.|Le copie salvate non si possono ritirare.|Les copies enregistrées ne peuvent pas être retirées.|保存済みの画像は取り消せません。|Não é possível recolher cópias salvas.|Gespeicherte Kopien bleiben erhalten.|저장된 사본은 회수할 수 없어요.
Link copied|Enlace copiado|Link copiato|Lien copié|リンクをコピーしました|Link copiado|Link kopiert|링크를 복사했어요
Press and hold to copy|Mantén pulsado para copiar|Tieni premuto per copiare|Appui long pour copier|長押しでコピー|Toque e segure para copiar|Zum Kopieren gedrückt halten|길게 눌러 복사하세요
Save the image first.|Guarda la imagen primero.|Prima salva l’immagine.|Enregistrez d’abord l’image.|先に画像を保存してください。|Salve a imagem primeiro.|Speichere zuerst das Bild.|먼저 이미지를 저장하세요.
Try again or share the link.|Inténtalo de nuevo o comparte el enlace.|Riprova o condividi il link.|Réessayez ou partagez le lien.|もう一度試すか、リンクを共有してください。|Tente novamente ou compartilhe o link.|Versuch es erneut oder teile den Link.|다시 시도하거나 링크를 공유하세요.
Please refresh to check the latest public version.|Actualiza para ver la última versión pública.|Aggiorna per vedere l’ultima versione pubblica.|Actualisez pour voir la dernière version publique.|更新して最新の公開版をご確認ください。|Atualize para ver a versão pública mais recente.|Lade die aktuelle öffentliche Version neu.|새로고침해서 최신 공개 버전을 확인하세요.
You can also share from the WeChat menu.|También puedes compartir desde el menú de WeChat.|Puoi condividere anche dal menu di WeChat.|Partage possible via le menu WeChat.|WeChatのメニューからも共有できます。|Você também pode compartilhar pelo menu do WeChat.|Du kannst auch über das WeChat-Menü teilen.|위챗 메뉴에서도 공유할 수 있어요.
Fan poster preview|Vista previa del póster|Anteprima del poster|Aperçu de l’affiche|応援ポスターのプレビュー|Prévia do pôster|Postervorschau|응원 포스터 미리보기
Press and hold to save. Saved copies cannot be recalled.|Mantén pulsado para guardar. Las copias guardadas no se pueden retirar.|Tieni premuto per salvare. Le copie salvate non si possono ritirare.|Appui long pour enregistrer. Les copies enregistrées ne peuvent pas être retirées.|長押しで保存。保存済みの画像は取り消せません。|Toque e segure para salvar. Cópias salvas não podem ser recolhidas.|Zum Speichern gedrückt halten. Gespeicherte Kopien bleiben erhalten.|길게 눌러 저장하세요. 저장된 사본은 회수할 수 없어요.
""")
)

READING.update(
    labels("""
{n} family like|{n} familia dio un me gusta|Piace a {n} famiglia|{n} famille a aimé|{n}家族がいいね|{n} família curtiu|{n} Familie gefällt das|{n}가족이 좋아해요
{n} family likes|{n} familias dieron un me gusta|Piace a {n} famiglie|{n} familles ont aimé|{n}家族がいいね|{n} famílias curtiram|{n} Familien gefällt das|{n}가족이 좋아해요
""")
)

READING.update(
    labels("""
Preview · not shared yet|Vista previa · aún sin compartir|Anteprima · non ancora condivisa|Aperçu · pas encore partagé|プレビュー · 未共有|Prévia · ainda não compartilhada|Vorschau · noch nicht geteilt|미리보기 · 공유 전
The cook|Quien cocinó|Chi ha cucinato|La personne qui a cuisiné|作った人|Quem cozinhou|Wer gekocht hat|요리한 분
Photo terms|Permiso de imagen|Consenso per le foto|Droit à l’image|写真の利用許諾|Uso de imagem|Einwilligung für Fotos|사진 사용 동의
Make changes|Editar|Modifica|Modifier|修正する|Editar|Bearbeiten|수정하기
""")
)

# Ordinary chat handoff, guest import and private preview.
READING.update(
    labels("""
Interview me in my selected language.|Hazme la entrevista en español desde la primera pregunta.|Fammi l’intervista in italiano fin dalla prima domanda.|Merci de mener cet entretien en français dès la première question.|最初の質問から日本語で取材してください。|Faça a entrevista em português desde a primeira pergunta.|Bitte führe das Interview von der ersten Frage an auf Deutsch.|첫 질문부터 한국어로 인터뷰해 주세요.
Copied · paste in the same chat|Copiado · pega en el mismo chat|Copiato · incolla nella stessa chat|Copié · collez dans le même fil|コピー済み · 元のチャットへ|Copiado · cole no mesmo chat|Kopiert · im selben Chat einfügen|복사 완료 · 같은 대화에 붙여넣기
Language|Idioma|Lingua|Langue|言語|Idioma|Sprache|언어
“Mum, can I be your reporter instead of doing the dishes?”|«Mamá, ¿hoy puedo hacerte una entrevista en vez de lavar los platos?»|«Mamma, oggi posso intervistarti invece di lavare i piatti?»|« Maman, je peux t’interviewer au lieu de faire la vaisselle ? »|「お母さん、今日は皿洗いの代わりに取材してもいい？」|“Mãe, hoje posso entrevistar você em vez de lavar a louça?”|„Mama, darf ich dich heute interviewen, statt abzuspülen?“|“엄마, 오늘은 설거지 대신 인터뷰해도 돼?”
What should I ask first?|¿Qué pregunto primero?|Da che domanda inizio?|Par quoi commencer ?|最初に何を聞こう？|O que pergunto primeiro?|Was frage ich zuerst?|뭐부터 물어볼까요?
Or choose its document (up to 500 KB)|O elige el archivo (máx. 500 KB)|Oppure scegli il file (max 500 KB)|Ou choisissez le fichier (500 Ko max.)|またはファイルを選ぶ（500 KBまで）|Ou escolha o arquivo (até 500 KB)|Oder Datei auswählen (bis 500 KB)|또는 파일 선택 (최대 500 KB)
Preview →|Vista previa →|Anteprima →|Aperçu →|プレビュー →|Prévia →|Vorschau →|미리보기 →
Create a family album|Crear un álbum familiar|Crea un album di famiglia|Créer un album de famille|家族のアルバムを作る|Criar um álbum de família|Familienalbum anlegen|가족 앨범 만들기
Prefer to edit by hand?|¿Prefieres editar a mano?|Preferisci scrivere a mano?|Saisir vous-même ?|自分で入力する|Prefere editar à mão?|Lieber selbst eingeben?|직접 입력할까요?
Interview import|Importar entrevista|Importa intervista|Importer un entretien|取材記録の読み込み|Importar entrevista|Interview importieren|인터뷰 가져오기
Cooking notes import|Importar notas de cocina|Importa appunti di cucina|Importer des notes de cuisine|調理記録の読み込み|Importar notas de preparo|Kochnotizen importieren|조리 기록 가져오기
Recipe export|Exportar receta|Esporta ricetta|Exporter la recette|レシピの書き出し|Exportar receita|Rezept exportieren|레시피 내보내기
Open tools and formats|Herramientas y formatos abiertos|Strumenti e formati aperti|Outils et formats ouverts|公開ツールと書式|Ferramentas e formatos abertos|Offene Tools und Formate|공개 도구와 형식
Copy correction request|Copiar instrucciones de corrección|Copia richiesta di correzione|Copier la demande de correction|修正依頼をコピー|Copiar pedido de correção|Korrekturanweisung kopieren|수정 요청 복사
Only this instruction is copied, without family data|Solo se copian las instrucciones, sin datos familiares|Solo le istruzioni, senza dati di famiglia|Seule la consigne est copiée, sans données familiales|指示のみをコピーします。家族の情報は含みません。|Só as instruções, sem dados da família|Nur die Anweisung, ohne Familiendaten|가족 정보 없이 지시문만 복사해요
View previous paste|Ver lo que pegaste antes|Vedi il testo incollato prima|Voir le texte collé précédemment|前に貼り付けた内容を見る|Ver o texto colado antes|Zuletzt eingefügten Text ansehen|이전에 붙여넣은 내용 보기
Paste the corrected reply|Pegar la respuesta corregida|Incolla la risposta corretta|Coller la réponse corrigée|修正後の回答を貼り付ける|Colar a resposta corrigida|Korrigierte Antwort einfügen|수정된 답변 붙여넣기
We couldn't read the full draft. Paste the correction request below into your original conversation.|Falta parte del borrador. Pega esta petición de corrección en el chat original.|Non riusciamo a leggere tutta la bozza. Incolla la richiesta di correzione nella chat originale.|Le brouillon est illisible en partie. Collez la demande de correction dans la discussion d’origine.|下書きを読み取れませんでした。下の修正依頼を元のチャットに貼ってください。|Não conseguimos ler o rascunho todo. Cole o pedido de correção na conversa original.|Der Entwurf konnte nicht vollständig gelesen werden. Füge die Korrekturanweisung im bisherigen Chat ein.|초안을 다 읽지 못했어요. 아래 수정 요청을 원래 대화에 붙여넣으세요.
Which one should we preview?|¿Qué quieres previsualizar?|Quale vuoi vedere in anteprima?|Quel aperçu souhaitez-vous voir ?|どちらをプレビューしますか？|Qual prévia você quer ver?|Welche Vorschau möchtest du sehen?|어느 쪽을 미리 볼까요?
Pasted reply|Respuesta pegada|Risposta incollata|Réponse collée|貼り付けた回答|Resposta colada|Eingefügte Antwort|붙여넣은 답변
Selected file|Archivo seleccionado|File selezionato|Fichier sélectionné|選択したファイル|Arquivo selecionado|Ausgewählte Datei|선택한 파일
You’re offline. Stay on this page and preview again when connected.|Sin conexión. Quédate aquí y vuelve a probar cuando tengas conexión.|Sei offline. Resta qui e riprova quando hai la connessione.|Hors ligne. Restez sur cette page et réessayez une fois en ligne.|オフラインです。このページを閉じずに、接続後にもう一度プレビューしてください。|Você está offline. Fique nesta página e tente de novo quando a conexão voltar.|Du bist offline. Bleib hier und versuche es wieder, sobald du online bist.|오프라인이에요. 이 페이지를 열어 두고 연결되면 다시 미리 보세요.
Paste one reply or choose one file, but not both.|Pega una respuesta o elige un archivo. Solo una opción.|Incolla una risposta o scegli un file, non entrambi.|Collez une réponse ou choisissez un fichier, pas les deux.|回答の貼り付けかファイルの選択、どちらか一つにしてください。|Cole uma resposta ou escolha um arquivo, apenas um dos dois.|Füge eine Antwort ein oder wähle eine Datei. Nur eins von beidem.|답변 붙여넣기와 파일 선택 중 하나만 해 주세요.
This exceeds 500 KB. Bring back only the final text draft. Add photos separately.|Supera los 500 KB. Trae solo el texto final. Añade las fotos aparte.|Supera i 500 KB. Importa solo la bozza finale e aggiungi le foto a parte.|Plus de 500 Ko. Gardez le texte final et ajoutez les photos à part.|500 KBを超えています。最後の下書きだけを貼り、写真は別に追加してください。|Passou de 500 KB. Traga só o texto final e adicione as fotos à parte.|Über 500 KB. Füge nur den letzten Textentwurf ein und lade Fotos separat hoch.|500 KB를 넘었어요. 마지막 초안만 붙여넣고 사진은 따로 추가하세요.
This preview is no longer valid. Paste or select the document again.|La vista previa caducó. Vuelve a pegar el texto o elegir el archivo.|Anteprima scaduta. Incolla di nuovo o scegli il file.|Aperçu expiré. Collez à nouveau le texte ou choisissez le fichier.|プレビューの期限が切れました。もう一度貼り付けるか、ファイルを選んでください。|A prévia expirou. Cole de novo ou selecione o arquivo.|Vorschau abgelaufen. Füge den Text erneut ein oder wähle die Datei.|미리보기가 만료됐어요. 다시 붙여넣거나 파일을 선택하세요.
Sign in or start an album|Entrar o crear álbum|Accedi o crea album|Connexion ou nouvel album|ログイン・新規作成|Entrar ou criar álbum|Anmelden oder Album anlegen|로그인 또는 앨범 만들기
Private preview · not saved yet|Vista privada · sin guardar|Anteprima privata · non salvata|Aperçu privé · non enregistré|自分だけのプレビュー · 未保存|Prévia privada · não salva|Private Vorschau · ungespeichert|나만 보는 미리보기 · 저장 전
An unnamed family dish|Plato familiar sin nombre|Piatto di famiglia senza nome|Plat de famille sans nom|まだ名前のない家の味|Prato da família sem nome|Familiengericht ohne Namen|이름 없는 우리 집 요리
Save separately in the private album|Guardar aparte en el álbum privado|Salva a parte nell’album privato|Enregistrer à part dans l’album privé|非公開アルバムに別途保存|Salvar à parte no álbum privado|Separat im privaten Album speichern|비공개 앨범에 따로 저장
Save privately today and ask about these next time.|Guárdalo en privado y pregunta por esto otro día.|Salva in privato e chiedi questi dettagli la prossima volta.|Gardez cette page en privé et posez ces questions une autre fois.|今日は非公開で保存して、続きはまた今度。|Salve em privado e pergunte sobre isso depois.|Speichere privat und frag beim nächsten Mal nach.|오늘은 비공개로 저장하고 다음에 물어보세요.
Read it back to the cook|Léeselo a quien cocinó|Rileggi a chi ha cucinato|Relisez la recette à la personne qui a cuisiné|作った人に読み聞かせよう|Leia para quem cozinhou|Lies es der Person vor, die gekocht hat|요리한 분께 읽어 드려요
Look for misidentified bottles, guessed quantities or actions the cook never mentioned.|Comprueba si la IA confundió algún frasco, adivinó cantidades o añadió pasos.|Controlla se l’IA ha confuso le bottiglie, inventato dosi o aggiunto passaggi.|Vérifiez si l’IA a confondu des bouteilles, inventé des quantités ou ajouté des gestes.|AIが瓶を取り違えたり、分量や手順を勝手に足したりしていないか確かめてください。|Veja se a IA confundiu frascos, inventou quantidades ou acrescentou etapas.|Prüfe, ob die KI Flaschen verwechselt, Mengen geraten oder Schritte erfunden hat.|AI가 병을 잘못 알아보거나 양과 단계를 지어내지 않았는지 확인하세요.
Import a corrected reply|Importar la respuesta corregida|Importa la risposta corretta|Importer la réponse corrigée|修正した回答を取り込む|Importar a resposta corrigida|Korrigierte Antwort importieren|수정한 답변 가져오기
Create album and continue|Crear álbum y continuar|Crea album e continua|Créer l’album et continuer|アルバムを作って続ける|Criar álbum e continuar|Album anlegen und weiter|앨범 만들고 계속
Connection failed. Tap to retry|Sin conexión. Toca para reintentar|Connessione non riuscita. Tocca per riprovare|Connexion impossible. Touchez pour réessayer|接続できません。タップして再試行|Falha na conexão. Toque para tentar novamente|Keine Verbindung. Zum Wiederholen tippen|연결 실패. 눌러서 다시 시도하세요
Continue reviewing|Seguir revisando|Continua la verifica|Continuer la vérification|確認を続ける|Continuar a revisão|Weiter prüfen|계속 확인하기
Sign in and continue|Entrar y continuar|Accedi e continua|Se connecter et continuer|ログインして続ける|Entrar e continuar|Anmelden und weiter|로그인하고 계속
My family authorized me to manage this album. I accept the|Mi familia me autorizó a gestionar el álbum. Acepto|La mia famiglia mi ha autorizzato a gestire l’album. Accetto|Ma famille m’autorise à gérer cet album. J’accepte|家族から管理を任されました。以下を読み、同意します。|Minha família me autorizou a cuidar do álbum. Aceito|Meine Familie hat mir die Verwaltung erlaubt. Ich akzeptiere|가족에게 앨범 관리 허락을 받았으며 다음 내용에 동의합니다.
Terms and Privacy Policy|Condiciones y política de privacidad|Termini e informativa sulla privacy|les conditions et la politique de confidentialité|利用規約とプライバシーポリシー|Termos e política de privacidade|Nutzungsbedingungen und Datenschutzrichtlinie|이용약관 및 개인정보 처리방침
Family location is public and used for distance estimates and fan club totals.|La ubicación familiar es pública y se usa para estimar distancias y elaborar estadísticas del club.|La zona della famiglia è pubblica e serve per stimare le distanze e le statistiche del fan club.|La région de la famille est publique et sert aux estimations de distance et aux statistiques du fan-club.|家族の地域は公開され、距離の目安やファンクラブの集計に使われます。|A região da família é pública e usada para estimar distâncias e calcular os totais do fã-clube.|Die Region der Familie ist öffentlich. Sie dient zur Entfernungsschätzung und für die Fanclub-Statistik.|가족 지역은 공개되며 거리 추정과 팬클럽 통계에 쓰여요.
dish name|nombre del plato|nome del piatto|nom du plat|料理名|nome do prato|Gericht|요리 이름
cook’s name|nombre de quien cocina|nome di chi cucina|nom de la personne en cuisine|作った人の名前|nome de quem cozinha|Name der kochenden Person|요리한 분의 이름
language|idioma|lingua|langue|言語|idioma|Sprache|언어
family provenance|procedencia familiar|provenienza della famiglia|origine familiale|家族のルーツ|origem da família|Herkunft der Familie|가족의 전승 지역
an ingredient or a cooking detail|un ingrediente o detalle de preparación|un ingrediente o dettaglio di preparazione|un ingrédient ou un détail de préparation|材料か作り方の一部|um ingrediente ou detalhe do preparo|eine Zutat oder ein Kochdetail|식재료 또는 조리 방법
first-level region|provincia o estado|provincia o stato|province ou État|都道府県・州など|estado ou província|Provinz oder Bundesland|시·도 또는 주
""")
)

READING.update(
    labels("""
LUNAR NEW YEAR　/　KITCHEN REPORTER|Año Nuevo lunar · Reportaje en la cocina|Capodanno lunare · Inviati in cucina|Nouvel An lunaire · Reportage en cuisine|春節 · 台所の記者|Ano-Novo Lunar · Repórter na cozinha|Mondneujahr · Küchenreportage|설날 · 주방 기자
“Mum, who in our family always grabs the first bite?”|«Mamá, ¿quién prueba siempre el primer bocado?»|«Mamma, chi si prende sempre il primo boccone?»|« Maman, qui se sert toujours en premier chez nous ? »|「お母さん、うちで真っ先に箸を伸ばすのは誰？」|“Mãe, quem sempre dá a primeira garfada?”|„Mama, wer greift bei uns immer zuerst zu?“|“엄마, 우리 집에서 누가 제일 먼저 한입 먹어?”
“If this dish had a fan club, who’d be first in line?”|«Si este plato tuviera un club de fans, ¿quién se apuntaría primero?»|«Se questo piatto avesse un fan club, chi si iscriverebbe per primo?»|« Si ce plat avait un fan-club, qui serait en tête de la file ? »|「この料理のファンクラブ、会員第1号は誰だと思う？」|“Se esse prato tivesse um fã-clube, quem entraria primeiro?”|„Wer wäre das erste Mitglied im Fanclub für dieses Gericht?“|“이 요리에 팬클럽이 생기면 누가 1호 팬일까?”
“I’d know yours with my eyes closed. What gives it away?”|«Reconocería el tuyo a ciegas. ¿Qué lo delata?»|«Lo riconoscerei a occhi chiusi. Da cosa si capisce che è tuo?»|« Je reconnaîtrais ton plat les yeux fermés. Qu’est-ce qui te trahit ? »|「目をつぶっても分かるよ。どこで分かると思う？」|“Reconheço o seu de olhos fechados. O que entrega?”|„Ich erkenne deins mit geschlossenen Augen. Was verrät dich?“|“눈 감고도 엄마가 만든 걸 알아. 어떻게 아는 걸까?”
“What’s the silliest thing I did as a kid to get another bite?”|«¿Qué travesura hacía de peque para conseguir otro bocado?»|«Che buffonata facevo da giovane per avere un altro boccone?»|« Quelle bêtise je faisais pour avoir une bouchée de plus ? »|「子どもの頃、もう一口欲しくてどんないたずらした？」|“Que bobagem eu fazia na infância pra ganhar mais um pedaço?”|„Was habe ich als Kind angestellt, um noch einen Bissen zu bekommen?“|“나 어릴 때 한입 더 먹으려고 무슨 엉뚱한 짓을 했어?”
“Who got the first taste when you learned this dish? What did they say?”|«¿Quién lo probó la primera vez? ¿Qué te dijo?»|«Chi l’ha assaggiato la prima volta? Che cosa ha detto?»|« Qui a goûté la première fois ? Qu’est-ce qu’on t’a dit ? »|「初めて作ったとき、誰が食べたの？何て言ってた？」|“Quem provou na primeira vez? O que disse?”|„Wer durfte es beim ersten Mal probieren? Was hieß es da?“|“처음 만들었을 때 누가 먹어 봤어? 뭐라고 했어?”
“That move was brilliant! Could I see the slow-motion replay?”|«¡Qué movimiento! ¿Me lo repites a cámara lenta?»|«Che mossa! Me la rifai al rallentatore?»|« Quel geste ! Tu me le refais au ralenti ? »|「今のかっこいい！もう一回スローで見せて？」|“Que movimento! Repete em câmera lenta?”|„Das sah toll aus! Noch mal in Zeitlupe?“|“방금 진짜 멋졌다! 슬로 모션으로 한 번 더 보여 줄래?”
Another question ↻|Otra pregunta ↻|Altra domanda ↻|Autre question ↻|別の質問 ↻|Outra pergunta ↻|Andere Frage ↻|다른 질문 ↻
""")
)

# A public recipe can include selected photos and stories.
READING.update(
    labels("""
Community & appeals|Comunidad y apelaciones|Comunità e ricorsi|Communauté et recours|コミュニティと異議申し立て|Comunidade e recursos|Community und Einsprüche|커뮤니티 및 이의 신청
Report status|Estado de la denuncia|Stato segnalazione|Suivi du signalement|通報状況|Status da denúncia|Meldestatus|신고 상태
Keep privately|En privado|In privato|En privé|非公開で保存|Em privado|Privat speichern|비공개 저장
Your album is open. Check the page and save it below.|Ya tienes el álbum abierto. Revisa la página y guárdala abajo.|Album aperto. Controlla la pagina e salvala qui sotto.|Album ouvert. Relisez la page et enregistrez-la en bas.|アルバムを開きました。内容を確認して下のボタンで保存してください。|Álbum aberto. Confira a página e salve abaixo.|Dein Album ist offen. Prüfe die Seite und speichere sie unten.|앨범을 열었어요. 내용을 확인한 뒤 아래에서 저장하세요.
Only tick verified details you want on the poster.|Marca solo los detalles confirmados que quieras en el cartel.|Spunta solo i dettagli verificati che vuoi sul poster.|Cochez uniquement les détails vérifiés à mettre sur l’affiche.|確認済みでポスターに載せたいものだけ選んでください。|Marque só os detalhes confirmados que quiser no pôster.|Wähle nur bestätigte Details für das Poster aus.|확인한 내용 중 포스터에 넣고 싶은 것만 선택하세요.
Festivals or topics · separate with commas|Fiestas o temas separados por comas|Feste o temi separati da virgole|Fêtes ou thèmes séparés par des virgules|行事・テーマをカンマで区切って入力|Festas ou temas separados por vírgulas|Feste oder Themen mit Komma trennen|명절이나 주제를 쉼표로 구분하세요
These tags will be searchable when you publish.|Al publicar, se podrá buscar por estas etiquetas.|Dopo la pubblicazione si potrà cercare per tag.|Ces mots-clés seront recherchables après publication.|公開後はこのタグで検索できます。|Após publicar, será possível buscar por essas etiquetas.|Nach der Veröffentlichung kann man nach diesen Tags suchen.|공개하면 이 태그로 검색할 수 있어요.
What do you call them?|¿Cómo le llamas?|Come chiami questa persona?|Comment l’appelez-vous ?|いつも何と呼んでいますか？|Como você chama essa pessoa?|Wie nennst du diese Person?|평소에 뭐라고 부르세요?
Lunar New Year, Christmas…|Año Nuevo lunar, Navidad…|Capodanno lunare, Natale…|Nouvel An lunaire, Noël…|旧正月, クリスマス…|Ano-Novo Lunar, Natal…|Mondneujahr, Weihnachten…|설날, 크리스마스…
Up to 8 tags, 50 characters each.|Hasta 8 etiquetas de 50 caracteres cada una.|Fino a 8 tag di 50 caratteri ciascuno.|8 mots-clés maximum, 50 caractères chacun.|タグは8個まで、各50文字以内です。|Até 8 etiquetas de 50 caracteres cada.|Bis zu 8 Tags mit je 50 Zeichen.|태그는 최대 8개, 각각 50자까지예요.
Try a comic cover|Probar portada de cómic|Prova la copertina a fumetti|Essayer une couverture BD|マンガ風にしてみる|Testar capa de quadrinhos|Comic-Cover ausprobieren|만화 표지 만들기
First download up to about 24.3 MB|Primera descarga de hasta 24,3 MB aprox.|Primo download fino a circa 24,3 MB|Premier téléchargement jusqu’à environ 24,3 Mo|初回ダウンロードは最大約24.3 MB|Primeiro download de até cerca de 24,3 MB|Erster Download bis ca. 24,3 MB|첫 다운로드 최대 약 24.3 MB
Comic cover|Portada de cómic|Copertina a fumetti|Couverture BD|マンガ風|Capa em quadrinhos|Comic-Cover|만화 표지
Original photo|Foto original|Foto originale|Photo d’origine|元の写真|Foto original|Originalfoto|원래 사진
Warm print, keep unfiltered compressed copy|Tonos cálidos · conservar copia comprimida sin filtro|Toni caldi · conserva la copia compressa senza filtro|Tons chauds · garder la copie compressée sans filtre|暖色仕上げ・加工前の圧縮版も保存|Tons quentes · manter cópia comprimida sem filtro|Warme Farben · komprimierte Kopie ohne Filter behalten|따뜻한 색감 · 필터 없는 압축본도 보관
Leave out the previous photo|No usar la foto anterior|Non usare la foto precedente|Retirer la photo précédente|前の写真を使わない|Não usar a foto anterior|Vorheriges Foto weglassen|이전 사진 제외
private|privada|privata|privée|非公開|privada|privat|비공개
Private · manager only|Privada · solo para quien gestiona el álbum|Privata · solo per chi gestisce l’album|Privée · gestionnaire uniquement|非公開・管理者のみ|Privada · só para quem administra|Privat · nur für die Albumverwaltung|비공개 · 관리자만
Unfiltered compressed photo|Foto comprimida sin filtro|Foto compressa senza filtro|Photo compressée sans filtre|フィルターなしの圧縮写真|Foto comprimida sem filtro|Komprimiertes Foto ohne Filter|필터 없는 압축 사진
Update from a document|Actualizar|Aggiorna|Mettre à jour|更新|Atualizar|Aktualisieren|업데이트
Read it back together|Repasad la receta en familia|Rileggete insieme|Relisez en famille|家族と一緒に確認|Confiram em família|Gemeinsam durchgehen|가족과 함께 확인해요
Family Share / 1|Acuerdo para compartir|Regole di condivisione|Règles de partage|共有の約束|Regras de compartilhamento|Regeln zum Teilen|공유 약속
View full photo|Ver foto completa|Vedi foto intera|Voir la photo entière|写真全体を見る|Ver foto inteira|Ganzes Foto ansehen|사진 전체 보기
Share this cover photo too|Publicar también esta foto de portada|Pubblica anche questa foto di copertina|Publier aussi cette photo de couverture|この表紙写真も公開する|Publicar também esta foto de capa|Dieses Titelbild ebenfalls veröffentlichen|이 표지 사진도 공개
Publish for other families|Publicar para otras familias|Pubblica per le altre famiglie|Publier pour les autres familles|ほかの家族に公開|Publicar para outras famílias|Für andere Familien veröffentlichen|다른 가족에게 공개
Withdraw all versions and make family memories private|Retirar todas las versiones y hacer privados los recuerdos familiares|Ritira tutte le versioni e rendi privati i ricordi di famiglia|Retirer toutes les versions et rendre les souvenirs familiaux privés|すべての版と家族の思い出を非公開にする|Retirar todas as versões e tornar privadas as memórias da família|Alle Versionen zurückziehen und Familienerinnerungen auf privat stellen|모든 버전과 가족 추억을 비공개로 전환
Published|Publicada|Pubblicata|Publiée|公開しました|Publicada|Veröffentlicht|공개했어요
Close|Cerrar|Chiudi|Fermer|閉じる|Fechar|Schließen|닫기
Browse with arrow keys · Right-click to save|Usa las flechas · Clic derecho para guardar|Usa le frecce · Clic destro per salvare|Flèches pour naviguer · Clic droit pour enregistrer|矢印キーで切り替え・右クリックで保存|Use as setas · Clique com o botão direito para salvar|Mit Pfeiltasten blättern · Rechtsklick zum Speichern|화살표 키로 넘기고 우클릭해서 저장하세요
Swipe to browse · Hold to save|Desliza para ver · Mantén pulsado para guardar|Scorri per sfogliare · Tieni premuto per salvare|Balayez pour parcourir · Appui long pour enregistrer|スワイプで切り替え・長押しで保存|Deslize para ver · Toque e segure para salvar|Wischen zum Blättern · Zum Speichern gedrückt halten|옆으로 넘기고 길게 눌러 저장하세요
Share|Compartir|Condividi|Partager|共有|Compartilhar|Teilen|공유
""")
)

READING.update(
    labels("""
Learned a little more?|¿Algo nuevo?|Novità in cucina?|Du nouveau ?|新しい発見は？|Alguma novidade?|Etwas Neues erfahren?|새로 알게 된 게 있나요?
Download previous version|Descargar versión anterior|Scarica la versione precedente|Télécharger la version précédente|前の版をダウンロード|Baixar versão anterior|Vorige Version herunterladen|이전 버전 다운로드
Add updates in the same chat, then choose “Organize recipe”. For a new chat, include the previous notes.|Añade lo nuevo al mismo chat y pulsa «Organizar receta». En un chat nuevo, incluye las notas anteriores.|Aggiungi le novità nella stessa chat e scegli «Organizza ricetta». Per una nuova chat, includi gli appunti precedenti.|Ajoutez les nouveautés dans le même fil, puis choisissez « Organiser la recette ». Pour un nouveau fil, joignez les notes précédentes.|同じチャットで続きを話し、「レシピをまとめる」を選んでください。新しいチャットには前回のメモを添えてください。|Acrescente as novidades no mesmo chat e escolha “Organizar receita”. Em um novo chat, inclua as notas anteriores.|Ergänze im selben Chat die neuen Angaben und wähle „Rezept ordnen“. Nimm in einen neuen Chat die bisherigen Notizen mit.|기존 대화에 내용을 추가한 뒤 ‘레시피 정리’를 선택하세요. 새 대화라면 지난 기록을 함께 보내세요.
Check the included notes|Revisar las notas incluidas|Controlla gli appunti inclusi|Vérifier les notes incluses|含まれるメモを確認|Conferir as notas incluídas|Enthaltene Notizen prüfen|포함된 기록 확인
Only the notes above and interview instructions are copied. Photos, memories, pride, letters and translations stay out.|Solo se copian las notas de arriba y las instrucciones. Se excluyen fotos, recuerdos, elogios, cartas y traducciones.|Si copiano solo gli appunti qui sopra e le istruzioni, senza foto, ricordi, elogi, lettere o traduzioni.|Seules les notes ci-dessus et les consignes seront copiées, sans photos, souvenirs, éloges, lettres ni traductions.|コピーするのは上のメモと取材の指示だけです。写真、思い出、自慢の言葉、手紙、訳文は含みません。|Só copiamos as notas acima e as instruções, sem fotos, memórias, elogios, cartas ou traduções.|Kopiert werden nur die Notizen oben und die Interviewanleitung, ohne Fotos, Erinnerungen, Lob, Briefe oder Übersetzungen.|위 기록과 인터뷰 지시문만 복사해요. 사진, 추억, 자랑 한마디, 편지, 번역은 제외해요.
Copy notes and interview instructions|Copiar notas e instrucciones|Copia appunti e istruzioni|Copier notes et consignes|メモと取材の指示をコピー|Copiar notas e instruções|Notizen und Anleitung kopieren|기록과 인터뷰 지시문 복사
Read the full prompt|Ver las instrucciones|Leggi le istruzioni|Voir les consignes|指示の全文を見る|Ver instruções completas|Ganze Anleitung lesen|전체 지시문 보기
Get prompts without previous notes|Instrucciones sin notas anteriores|Istruzioni senza gli appunti|Consignes sans les notes|前回のメモなしで始める|Instruções sem notas anteriores|Anleitung ohne alte Notizen|지난 기록 없이 시작
This is a complete replacement. Missing details are not carried over.|Esta versión sustituye a la anterior. Lo que falte no se copiará.|La nuova versione sostituisce la precedente. I dati mancanti non verranno copiati.|Cette version remplace la précédente. Les éléments absents ne seront pas repris.|全文を更新します。今回記載のない項目は引き継がれません。|Esta versão substitui a anterior. Dados ausentes não serão copiados.|Die neue Version ersetzt die bisherige. Fehlende Angaben werden nicht übernommen.|새 내용으로 전체를 교체해요. 빠진 내용은 이어지지 않아요.
Compare previous|Ver versión anterior|Vedi versione precedente|Voir la version précédente|前の版と比較|Ver versão anterior|Vorige Version ansehen|이전 버전과 비교
What changed since last time?|¿Qué ha cambiado?|Cosa è cambiato?|Quoi de neuf ?|前回との違い|O que mudou?|Was hat sich geändert?|지난번과 달라진 점
Double-check|Revisa este cambio|Ricontrolla|À vérifier|要確認|Confira|Bitte prüfen|다시 확인
Missing this time|Falta esta vez|Manca ora|Absent cette fois|今回は記載なし|Faltou desta vez|Fehlt diesmal|이번에 빠짐
New|Nuevo|Nuovo|Ajout|追加|Novo|Neu|추가
Changed|Modificado|Modificato|Modifié|変更|Alterado|Geändert|변경
Before|Antes|Prima|Avant|前回|Antes|Vorher|이전
Now|Ahora|Ora|Maintenant|今回|Agora|Jetzt|현재
Cook’s credit|Nombre de quien cocina|Chi cucina|Nom en cuisine|料理した人|Quem cozinha|Wer kocht|요리한 분
Festivals or topics|Fiestas o temas|Feste o temi|Fêtes ou thèmes|行事・テーマ|Festas ou temas|Feste oder Themen|명절·주제
Original language|Idioma original|Lingua originale|Langue d’origine|元の言語|Idioma original|Originalsprache|원래 언어
Fill in missing details · optional|Completar datos · opcional|Completa i dati mancanti · facoltativo|Compléter les informations · facultatif|足りない情報を追加・任意|Completar dados · opcional|Fehlende Angaben ergänzen · optional|빠진 정보 추가 · 선택 사항
Add family roots · optional|Añadir raíces familiares · opcional|Aggiungi le origini familiari · facoltativo|Ajouter les origines familiales · facultatif|家族に伝わった地域を追加・任意|Adicionar raízes familiares · opcional|Familiäre Wurzeln ergänzen · optional|가족에게 전해진 지역 추가 · 선택
Family provenance|Raíces familiares|Radici familiari|Origines familiales|家族に伝わった地域|Raízes da família|Familiäre Wurzeln|가족에게 전해진 지역
No first-level region|Sin provincia o estado|Nessuna regione applicabile|Sans région applicable|該当する州・省なし|Sem estado ou província|Keine passende Region|해당 시·도 없음
City|Ciudad|Città|Ville|市区町村|Cidade|Stadt|도시
Ingredients and amounts|Ingredientes y cantidades|Ingredienti e quantità|Ingrédients et quantités|材料と分量|Ingredientes e quantidades|Zutaten und Mengen|재료와 분량
Steps|Pasos|Passaggi|Étapes|手順|Etapas|Schritte|순서
Questions for next time|Para la próxima vez|Da chiedere la prossima volta|À demander la prochaine fois|次回聞くこと|Perguntas para a próxima vez|Fragen fürs nächste Mal|다음에 물어볼 것
Measured|Medido|Misurato|Mesuré|実測|Medido|Gemessen|실측
Yes|Sí|Sì|Oui|はい|Sim|Ja|예
Version changed|La versión cambió|Versione cambiata|La version a changé|版が変わりました|A versão mudou|Version geändert|버전이 바뀌었어요
This preview was already saved.|Ya se guardó esta vista previa.|Questa anteprima è già stata salvata.|Cet aperçu est déjà enregistré.|この内容はすでに保存済みです。|Esta prévia já foi salva.|Diese Vorschau ist bereits gespeichert.|이미 저장된 미리보기예요.
Sharing paused. See Community & appeals for details.|Publicación en pausa. Consulta Comunidad y apelaciones.|Pubblicazione sospesa. Vedi Comunità e ricorsi.|Publication suspendue. Voir Communauté et recours.|公開を保留中です。コミュニティと異議申し立てをご確認ください。|Publicação em pausa. Veja Comunidade e recursos.|Veröffentlichung pausiert. Siehe Community und Einsprüche.|공개가 보류됐어요. 커뮤니티 및 이의 신청에서 확인하세요.
Your photo stays private. The recipe will be shared without it.|La foto sigue privada. Se publicará la receta sin foto.|La foto resta privata. La ricetta verrà pubblicata senza foto.|La photo reste privée. La recette sera publiée sans elle.|写真は非公開のまま、レシピのみ公開します。|A foto continua privada. A receita será publicada sem ela.|Dein Foto bleibt privat. Das Rezept wird ohne Foto veröffentlicht.|사진은 비공개로 두고 레시피만 공개해요.
Photo preview changed or expired. Nothing was published. Please review again.|La vista previa cambió o caducó. No se publicó nada. Revisa de nuevo.|Anteprima cambiata o scaduta. Nulla è stato pubblicato. Ricontrolla.|Aperçu modifié ou expiré. Rien n’a été publié. Vérifiez à nouveau.|写真のプレビューが変更または期限切れになりました。まだ公開していません。もう一度確認してください。|A prévia mudou ou expirou. Nada foi publicado. Confira de novo.|Fotovorschau geändert oder abgelaufen. Nichts veröffentlicht. Bitte erneut prüfen.|사진 미리보기가 바뀌었거나 만료됐어요. 공개되지 않았으니 다시 확인하세요.
""")
)

READING.update(
    labels("""
Sign back in to keep this page|Vuelve a entrar para guardar esta página|Accedi di nuovo per salvare la pagina|Reconnectez-vous pour garder cette page|再ログインして保存|Entre de novo para salvar esta página|Zum Speichern erneut anmelden|다시 로그인해 저장하세요
Your words are still here. Use the same account, then save again.|Tu texto sigue aquí. Entra con la misma cuenta y vuelve a guardar.|Il testo è ancora qui. Accedi con lo stesso account e salva di nuovo.|Votre texte est toujours là. Utilisez le même compte et enregistrez à nouveau.|書いた言葉は残っています。同じアカウントでログインし、もう一度保存してください。|Seu texto continua aqui. Use a mesma conta e salve novamente.|Dein Text ist noch da. Melde dich mit demselben Konto an und speichere erneut.|작성한 글이 남아 있어요. 같은 계정으로 로그인하고 다시 저장하세요.
Username|Usuario|Nome utente|Identifiant|ユーザー名|Usuário|Benutzername|사용자 이름
Password|Contraseña|Password|Mot de passe|パスワード|Senha|Passwort|비밀번호
Sign back in|Volver a entrar|Accedi di nuovo|Se reconnecter|再ログイン|Entrar novamente|Erneut anmelden|다시 로그인
Choose a listed province or state.|Elige una provincia o estado de la lista.|Scegli una regione in elenco.|Choisissez une région dans la liste.|一覧から地域を選んでください。|Escolha um estado ou província da lista.|Bitte eine Region aus der Liste wählen.|목록에서 지역을 선택하세요.
Leave links and contact details out of the family name.|No incluyas enlaces ni datos de contacto en el nombre del álbum.|Non inserire link o contatti nel nome dell’album.|Pas de liens ni de coordonnées dans le nom de l’album.|アルバム名にリンクや連絡先を入れないでください。|Não inclua links ou contatos no nome do álbum.|Keine Links oder Kontaktdaten im Albumnamen.|앨범 이름에 링크나 연락처를 넣지 마세요.
Continue later|Continuar más tarde|Continua più tardi|Continuer plus tard|あとで続ける|Continuar mais tarde|Später fortfahren|나중에 계속하기
Download private draft|Descargar borrador privado|Scarica bozza privata|Télécharger le brouillon privé|非公開の下書きを保存|Baixar rascunho privado|Privaten Entwurf herunterladen|비공개 초안 다운로드
Copy draft|Copiar borrador|Copia bozza|Copier le brouillon|下書きをコピー|Copiar rascunho|Entwurf kopieren|초안 복사
This unencrypted file may contain private memories. Save it on your own device and open it under Import & publish next time.|Este archivo sin cifrar puede incluir recuerdos privados. Guárdalo en tu dispositivo y ábrelo en «Importar y publicar» la próxima vez.|Il file non è cifrato e può contenere ricordi privati. Salvalo sul tuo dispositivo e riaprilo in «Importa e pubblica».|Ce fichier non chiffré peut contenir des souvenirs privés. Gardez-le sur votre appareil et ouvrez-le dans « Importer et publier » la prochaine fois.|暗号化されていないファイルに個人的な思い出も含まれます。自分の端末に保存し、次回は「取り込み・公開」から開いてください。|Este arquivo não criptografado pode incluir memórias privadas. Salve-o no seu dispositivo e abra-o em «Importar e publicar» da próxima vez.|Die unverschlüsselte Datei kann private Erinnerungen enthalten. Speichere sie auf deinem eigenen Gerät. Öffne sie später unter „Importieren und veröffentlichen“.|암호화되지 않은 파일에 비공개 추억이 포함됩니다. 본인 기기에만 저장하고 다음에 ‘가져오기 및 공개’에서 여세요.
Preview expired. Paste or upload the reply again.|La vista previa caducó. Pega o sube la respuesta de nuevo.|Anteprima scaduta. Incolla o carica di nuovo la risposta.|Aperçu expiré. Collez ou importez à nouveau la réponse.|プレビューの期限が切れました。回答を再度貼り付けるかアップロードしてください。|A prévia expirou. Cole ou envie a resposta novamente.|Vorschau abgelaufen. Füge die Antwort erneut ein oder lade sie hoch.|미리보기가 만료됐어요. 답변을 다시 붙여넣거나 올려 주세요.
Reselect the photo|Vuelve a elegir la foto|Seleziona di nuovo la foto|Resélectionnez la photo|写真を選び直してください|Selecione a foto novamente|Foto erneut wählen|사진을 다시 선택하세요
＋ Add a note or photos|＋ Añadir texto o fotos|＋ Aggiungi una nota o foto|＋ Ajouter un mot ou des photos|＋ 文章や写真を追加|＋ Adicionar texto ou fotos|＋ Notiz oder Fotos hinzufügen|＋ 글이나 사진 추가
A moment to remember|Un recuerdo|Un ricordo|Un souvenir|残したい思い出|Uma lembrança|Eine Erinnerung|기억하고 싶은 순간
Even one thing someone said at dinner…|Hasta una frase de la cena…|Anche solo una frase detta a tavola…|Même une phrase entendue à table…|食卓でのひと言だけでも…|Até uma frase dita à mesa…|Auch ein einzelner Satz beim Essen …|밥상에서 나눈 한마디도 좋아요…
Choose photos|Elegir fotos|Scegli foto|Choisir des photos|写真を選ぶ|Escolher fotos|Fotos wählen|사진 선택
Choose up to 10 photos, 10 MB total|Hasta 10 fotos, 10 MB en total|Fino a 10 foto, 10 MB in tutto|10 photos maximum, 10 Mo au total|写真は10枚、合計10 MBまで|Até 10 fotos, 10 MB no total|Bis zu 10 Fotos, insgesamt 10 MB|사진 최대 10장, 총 10 MB
Measurement photos · show below ingredients if shared|Fotos de medidas · al publicarlas aparecen bajo los ingredientes|Foto delle misure · se pubblicate appaiono sotto gli ingredienti|Photos des mesures · sous les ingrédients si publiées|分量の写真 · 公開すると材料の下に表示|Fotos das medidas · se publicadas, aparecem sob os ingredientes|Mengenfotos · nach Freigabe unter den Zutaten|계량 사진 · 공개하면 재료 아래에 표시
Save privately|Guardar en privado|Salva in privato|Enregistrer en privé|非公開で保存|Salvar em privado|Privat speichern|비공개로 저장
Bring back just the memories|Importar solo recuerdos|Importa solo i ricordi|Importer seulement les souvenirs|思い出だけ取り込む|Importar só as memórias|Nur Erinnerungen importieren|추억만 가져오기
Get interview prompts|Ver instrucciones|Istruzioni per l’intervista|Consignes d’entretien|インタビューの指示を開く|Instruções da entrevista|Interviewanleitung öffnen|인터뷰 지침 보기
Or choose a document|O elige un documento|Oppure scegli un documento|Ou choisir un document|またはファイルを選択|Ou escolha um documento|Oder Datei auswählen|또는 문서 선택
Save only memories privately|Guardar solo recuerdos en privado|Salva solo i ricordi in privato|Enregistrer seulement les souvenirs en privé|思い出だけ非公開で保存|Salvar só as memórias em privado|Nur Erinnerungen privat speichern|추억만 비공개로 저장
Current cover|Portada actual|Copertina attuale|Couverture actuelle|この版の表紙|Capa atual|Aktuelles Titelbild|현재 표지
Public ↗|Público ↗|Pubblico ↗|Public ↗|公開中 ↗|Público ↗|Öffentlich ↗|공개 중 ↗
Make private|Pasar a privado|Rendi privato|Rendre privé|非公開に戻す|Tornar privado|Privat stellen|비공개로 전환
Private|Privado|Privato|Privé|非公開|Privado|Privat|비공개
Edit note|Editar texto|Modifica nota|Modifier la note|文章を編集|Editar texto|Notiz bearbeiten|글 수정
Family photo|Foto familiar|Foto di famiglia|Photo de famille|家族写真|Foto de família|Familienfoto|가족사진
What others will see|Lo que verán los demás|Cosa vedranno gli altri|Ce que les autres verront|ほかの人に見える内容|O que os outros vão ver|Das sehen andere|다른 사람에게 보이는 내용
Memories can be published only with a public recipe. Anyone with a public link can view them. Withdrawing the recipe makes them private. Saved copies cannot be recalled.|Solo puedes publicar recuerdos si la receta es pública. Quien tenga el enlace público puede verlos. Al retirar la receta, pasan a ser privados. Las copias guardadas no se pueden recuperar.|Puoi pubblicare ricordi solo se la ricetta è pubblica. Chiunque abbia il link pubblico può vederli. Ritirando la ricetta, i ricordi diventano privati. Le copie salvate non si possono ritirare.|Les souvenirs ne peuvent être publiés que si la recette est publique. Toute personne ayant le lien public peut les voir. Ils redeviennent privés au retrait de la recette. Les copies enregistrées ne peuvent pas être retirées.|思い出はレシピが公開されている場合のみ公開できます。公開リンクを知っている人は誰でも閲覧できます。レシピを非公開にすると思い出も非公開になります。保存済みのコピーは回収できません。|Só pode publicar memórias se a receita for pública. Qualquer pessoa com o link público pode vê-las. Ao retirar a receita, elas tornam-se privadas. Não é possível recuperar cópias guardadas.|Erinnerungen können nur bei öffentlichen Rezepten veröffentlicht werden. Alle mit dem öffentlichen Link können sie sehen. Ziehst du das Rezept zurück, werden sie privat. Gespeicherte Kopien bleiben erhalten.|레시피가 공개되어야 추억도 공개할 수 있어요. 공개 링크를 가진 누구나 볼 수 있어요. 레시피를 내리면 추억도 비공개로 바뀌어요. 저장된 사본은 회수할 수 없어요.
Publish just this one|Publicar solo esto|Pubblica solo questo|Publier uniquement cet élément|この一件だけ公開|Publicar só este item|Nur diesen Eintrag veröffentlichen|이 항목만 공개
Keep private|Mantener en privado|Mantieni privato|Garder privé|非公開のままにする|Manter privado|Privat lassen|비공개 유지
Delete…|Eliminar…|Elimina…|Supprimer…|削除…|Excluir…|Löschen…|삭제…
Delete this photo?|¿Eliminar esta foto?|Eliminare questa foto?|Supprimer cette photo ?|この写真を削除しますか？|Excluir esta foto?|Dieses Foto löschen?|이 사진을 삭제할까요?
Delete this memory?|¿Eliminar este recuerdo?|Eliminare questo ricordo?|Supprimer ce souvenir ?|この思い出を削除しますか？|Excluir esta lembrança?|Diese Erinnerung löschen?|이 추억을 삭제할까요?
This photo will be removed from every version that uses it as a cover. The recipe stays.|Se quitará de todas las versiones que la usan como portada. Se conserva la receta.|Verrà rimossa da tutte le versioni che la usano come copertina. La ricetta rimane.|Elle sera retirée de toutes les versions qui l’utilisent en couverture. La recette restera.|この写真を表紙に使っているすべての版から写真が消えます。レシピは残ります。|A foto será removida de todas as versões que a usam como capa. A receita fica.|Das Foto verschwindet aus allen Versionen, die es als Titelbild nutzen. Das Rezept bleibt.|이 사진을 표지로 쓰는 모든 버전에서 사진이 사라져요. 레시피는 그대로 남아요.
Translations of this memory will also be deleted.|También se eliminarán las traducciones de este recuerdo.|Verranno eliminate anche le traduzioni di questo ricordo.|Les traductions de ce souvenir seront aussi supprimées.|この思い出の翻訳も削除されます。|As traduções desta lembrança também serão excluídas.|Auch die Übersetzungen dieser Erinnerung werden gelöscht.|이 추억의 번역도 함께 삭제돼요.
This can’t be undone. Copies others have saved cannot be recalled.|No se puede deshacer ni retirar las copias que otras personas hayan guardado.|Non puoi annullare l’operazione o ritirare le copie salvate da altri.|Cette action est irréversible. Les copies enregistrées par d’autres ne peuvent pas être retirées.|削除は取り消せません。ほかの人が保存したコピーは回収できません。|Esta ação é irreversível. Não é possível recolher cópias salvas por outras pessoas.|Das lässt sich nicht rückgängig machen. Kopien, die andere gespeichert haben, bleiben erhalten.|삭제하면 복구할 수 없어요. 다른 사람이 저장한 사본은 회수할 수 없어요.
Keep in album|Conservar en el álbum|Tieni nell’album|Garder dans l’album|アルバムに残す|Manter no álbum|Im Album behalten|앨범에 남기기
Confirm deletion|Confirmar eliminación|Conferma eliminazione|Confirmer la suppression|削除する|Confirmar exclusão|Löschen bestätigen|삭제 확인
This entry changed. Check the album again.|Este contenido ha cambiado. Vuelve a revisar el álbum.|La voce è cambiata. Ricontrolla l’album.|Cet élément a changé. Vérifiez à nouveau l’album.|内容が変わりました。アルバムでもう一度確認してください。|Este item mudou. Confira o álbum novamente.|Der Eintrag hat sich geändert. Prüfe das Album erneut.|내용이 바뀌었어요. 앨범을 다시 확인해 주세요.
Remove photo|Quitar foto|Rimuovi foto|Retirer la photo|写真を外す|Remover foto|Foto entfernen|사진 제외
Select the photos to keep again.|Vuelve a elegir las fotos que quieras conservar.|Seleziona di nuovo le foto da tenere.|Resélectionnez les photos à garder.|残したい写真を選び直してください。|Selecione de novo as fotos que quer manter.|Wähle die gewünschten Fotos erneut aus.|남길 사진을 다시 선택하세요.
Clear selection|Quitar selección|Annulla selezione|Effacer la sélection|選択を解除|Limpar seleção|Auswahl aufheben|선택 해제
Photo preview|Vista previa de la foto|Anteprima foto|Aperçu de la photo|写真のプレビュー|Prévia da foto|Fotovorschau|사진 미리보기
Enable JavaScript or use JPEG, PNG or a WebP up to 8 MP.|Activa JavaScript o usa JPEG, PNG o WebP de hasta 8 MP.|Attiva JavaScript o usa JPEG, PNG o WebP fino a 8 MP.|Activez JavaScript ou utilisez un JPEG, un PNG ou un WebP de 8 Mpx maximum.|JavaScriptを有効にするか、JPEG、PNG、または800万画素以内のWebPを選んでください。|Ative o JavaScript ou use JPEG, PNG ou WebP de até 8 MP.|Aktiviere JavaScript oder verwende JPEG, PNG oder WebP bis 8 MP.|자바스크립트를 켜거나 JPEG, PNG 또는 800만 화소 이하의 WebP를 선택하세요.
Choose JPG, PNG or WebP up to 10 MB and 25 MP.|Elige JPG, PNG o WebP de hasta 10 MB y 25 MP.|Scegli JPG, PNG o WebP fino a 10 MB e 25 MP.|Choisissez un JPG, PNG ou WebP de 10 Mo et 25 Mpx maximum.|10 MB・2500万画素以内のJPG、PNG、WebPを選んでください。|Escolha JPG, PNG ou WebP de até 10 MB e 25 MP.|Wähle JPG, PNG oder WebP mit max. 10 MB und 25 MP.|10 MB, 2,500만 화소 이하의 JPG, PNG 또는 WebP를 선택하세요.
Making the cover. You can save the photo now.|Creando portada. Ya puedes guardar la foto.|Copertina in corso. Puoi già salvare la foto.|Couverture en cours. Vous pouvez déjà enregistrer la photo.|表紙を作成中です。今すぐ写真を保存することもできます。|Criando a capa. Você já pode salvar a foto.|Titelbild wird erstellt. Du kannst das Foto schon speichern.|표지 제작 중이에요. 사진은 지금 저장해도 돼요.
""")
)

# Sent only with the private save form, in the selected language.
SAVE_MESSAGES = labels("""
Unreadable photo or over 25 MP|Foto ilegible o de más de 25 MP|Foto illeggibile o oltre 25 MP|Photo illisible ou de plus de 25 Mpx|写真が開けないか、2500万画素を超えています|Foto ilegível ou acima de 25 MP|Foto unlesbar oder über 25 MP|사진을 열 수 없거나 2,500만 화소를 초과해요
Could not save this photo. Retry or remove it.|No se guardó la foto. Reintenta o quítala.|Foto non salvata. Riprova o rimuovila.|Photo non enregistrée. Réessayez ou retirez-la.|写真を保存できませんでした。再試行するか写真を外してください。|Foto não salva. Tente de novo ou remova a foto.|Foto nicht gespeichert. Erneut versuchen oder Foto entfernen.|사진을 저장하지 못했어요. 다시 시도하거나 사진을 빼 주세요.
Please sign in again.|Vuelve a entrar.|Accedi di nuovo.|Reconnectez-vous.|再ログインしてください。|Entre novamente.|Bitte erneut anmelden.|다시 로그인하세요.
Save not confirmed. Stay here and save again. Your recipe won’t be duplicated.|Sin confirmación. Quédate aquí y guarda de nuevo. No se duplicará la receta.|Salvataggio non confermato. Resta qui e salva di nuovo. Non ci saranno duplicati.|Enregistrement non confirmé. Restez ici et réessayez. La recette ne sera pas dupliquée.|保存を確認できません。このページでもう一度保存してください。重複しません。|Sem confirmação. Fique aqui e salve de novo. A receita não será duplicada.|Speicherung unbestätigt. Bleib hier und speichere erneut. Das Rezept wird nicht doppelt angelegt.|저장이 확인되지 않았어요. 여기서 다시 저장하세요. 레시피가 중복되지 않아요.
Too many attempts. Try again later.|Demasiados intentos. Inténtalo más tarde.|Troppi tentativi. Riprova più tardi.|Trop de tentatives. Réessayez plus tard.|試行回数が多すぎます。しばらくしてから再試行してください。|Muitas tentativas. Tente mais tarde.|Zu viele Versuche. Bitte später erneut versuchen.|시도가 너무 많아요. 잠시 후 다시 시도하세요.
Signed in. Please save again.|Sesión iniciada. Guarda de nuevo.|Accesso riuscito. Salva di nuovo.|Connexion réussie. Enregistrez à nouveau.|ログインしました。もう一度保存してください。|Você entrou. Salve novamente.|Angemeldet. Bitte erneut speichern.|로그인했어요. 다시 저장하세요.
Preview expired. Please import again.|Vista previa caducada. Vuelve a importar.|Anteprima scaduta. Importa di nuovo.|Aperçu expiré. Réimportez la réponse.|期限切れです。もう一度取り込んでください。|Prévia expirada. Importe novamente.|Vorschau abgelaufen. Bitte erneut importieren.|미리보기가 만료됐어요. 다시 가져오세요.
Another album is open. Sign out of that account first.|Hay otro álbum abierto. Cierra primero esa sesión.|È aperto un altro album. Esci prima da quell’account.|Un autre album est ouvert. Déconnectez-vous d’abord de ce compte.|別のアルバムが開いています。先にログアウトしてください。|Outro álbum está aberto. Saia dessa conta primeiro.|Ein anderes Album ist offen. Melde dich dort zuerst ab.|다른 앨범이 열려 있어요. 해당 계정에서 먼저 로그아웃하세요.
Check the original username and password.|Comprueba el usuario y la contraseña originales.|Controlla nome utente e password originali.|Vérifiez l’identifiant et le mot de passe du compte initial.|元のユーザー名とパスワードを確認してください。|Confira o usuário e a senha originais.|Prüfe Benutzername und Passwort des ursprünglichen Kontos.|기존 계정 이름과 비밀번호를 확인하세요.
Could not confirm sign-in. Try again.|No se confirmó el acceso. Reintenta.|Accesso non confermato. Riprova.|Connexion non confirmée. Réessayez.|ログインを確認できません。再試行してください。|Login não confirmado. Tente novamente.|Anmeldung nicht bestätigt. Bitte erneut versuchen.|로그인이 확인되지 않았어요. 다시 시도하세요.
Saving…|Guardando…|Salvataggio…|Enregistrement…|保存中…|Salvando…|Wird gespeichert…|저장 중…
Please wait and save again.|Espera y vuelve a guardar.|Attendi e salva di nuovo.|Patientez puis enregistrez à nouveau.|しばらくしてから再度保存してください。|Aguarde e salve novamente.|Bitte warten und erneut speichern.|잠시 후 다시 저장하세요.
Already saved or updated. Your latest changes haven’t overwritten it.|Ya se guardó o actualizó. Tus últimos cambios no sobrescribieron la versión guardada.|Già salvata o aggiornata. Le ultime modifiche non hanno sovrascritto la versione salvata.|Déjà enregistrée ou mise à jour. Vos modifications n’ont pas écrasé la version enregistrée.|保存済み、または新版があります。今回の変更で上書きしていません。|Já foi salva ou atualizada. As últimas alterações não substituíram a versão salva.|Bereits gespeichert oder aktualisiert. Deine letzten Änderungen haben nichts überschrieben.|이미 저장되었거나 새 버전이 있어요. 이번 수정으로 덮어쓰지 않았어요.
Open saved version|Abrir versión guardada|Apri versione salvata|Ouvrir la version enregistrée|保存済みの版を見る|Abrir versão salva|Gespeicherte Version öffnen|저장된 버전 열기
Preview expired. Copy your words and import the reply again.|Vista previa caducada. Copia lo que escribiste y vuelve a importar la respuesta.|Anteprima scaduta. Copia il tuo testo e importa di nuovo la risposta.|Aperçu expiré. Copiez votre texte puis réimportez la réponse.|期限切れです。書いた言葉をコピーしてから回答を再度取り込んでください。|Prévia expirada. Copie seu texto e importe a resposta de novo.|Vorschau abgelaufen. Kopiere deinen Text und importiere die Antwort erneut.|미리보기가 만료됐어요. 직접 쓴 글을 복사한 뒤 답변을 다시 가져오세요.
Up to 10 photos, 10 MB total.|Hasta 10 fotos y 10 MB en total.|Fino a 10 foto e 10 MB totali.|10 photos, 10 Mo au total maximum.|写真は10枚、合計10 MBまでです。|Até 10 fotos e 10 MB no total.|Bis zu 10 Fotos, insgesamt 10 MB.|사진 최대 10장, 총 10 MB까지예요.
Preparing photos|Preparando fotos|Preparazione foto|Préparation des photos|写真を準備中|Preparando fotos|Fotos vorbereiten|사진 준비 중
""")

READING.update(
    labels("""
Public location · “I made it” defaults to your family location|Lugar público · «¡Me salió!» usa por defecto el de tu familia|Luogo pubblico · «Ce l’ho fatta!» usa di base quello della famiglia|Lieu public · « J’ai réussi ! » utilise par défaut le lieu de votre famille|公開地域・「できました！」では家族の地域が初期値です|Local público · “Consegui!” usa por padrão o local da família|Öffentlicher Ort · Bei „Es ist gelungen!“ gilt standardmäßig der Familienort|공개 지역 · ‘성공했어요’ 선택 시 기본값은 가족의 지역이에요
Public under your family name. Omit addresses.|Se publica a nombre de tu familia. No incluyas direcciones.|Pubblicata a nome della famiglia. Non inserire indirizzi.|Publié au nom de votre famille. N’indiquez pas d’adresse.|家族名で公開されます。住所は書かないでください。|Publicado em nome da família. Não inclua endereços.|Öffentlich im Namen deiner Familie. Bitte keine Adressen angeben.|가족 이름으로 공개돼요. 상세 주소는 쓰지 마세요.
Choose a country or territory|Elige un país o territorio|Scegli un Paese o territorio|Choisissez un pays ou territoire|国・地域を選んでください|Escolha um país ou território|Land oder Gebiet auswählen|국가나 지역을 선택하세요
Your reply refers to a different version. The ingredients may be in a different order.|Tu respuesta se refiere a otra versión. El orden de los ingredientes puede ser distinto.|La risposta si riferisce a un’altra versione. Gli ingredienti potrebbero essere in un ordine diverso.|La réponse concerne une autre version. L’ordre des ingrédients peut être différent.|この記録は別の版のものです。材料の順番が違う場合があります。|A resposta se refere a outra versão. A ordem dos ingredientes pode ser diferente.|Die Antwort bezieht sich auf eine andere Version. Die Reihenfolge der Zutaten kann abweichen.|다른 버전의 기록이에요. 재료 순서가 다를 수 있어요.
Preview on the original version|Ver con la versión original|Anteprima sulla versione originale|Aperçu sur la version d’origine|元の版でプレビュー|Prévia na versão original|Vorschau mit der ursprünglichen Version|원래 버전에서 미리보기
This reply doesn’t match. Open the recipe link you cooked from and paste the full reply.|La respuesta no coincide. Abre el enlace de la receta que usaste y pega la respuesta completa.|La risposta non corrisponde. Apri il link della ricetta che hai seguito e incolla la risposta completa.|La réponse ne correspond pas. Ouvrez le lien de la recette suivie et collez toute la réponse.|この版と一致しません。調理時に使ったレシピのリンクを開き、回答を丸ごと貼り付けてください。|A resposta não corresponde. Abra o link da receita que usou e cole a resposta completa.|Die Antwort passt nicht. Öffne den Rezeptlink, mit dem du gekocht hast, und füge die ganze Antwort ein.|기록이 맞지 않아요. 요리할 때 사용한 레시피 링크를 열고 답변 전체를 붙여넣으세요.
Paste one complete reply or upload a text file up to 500 KB.|Pega la respuesta completa o sube un archivo de texto de hasta 500 KB.|Incolla la risposta completa o carica un file di testo fino a 500 KB.|Collez la réponse complète ou importez un fichier texte de 500 Ko maximum.|回答をすべて貼り付けるか、500 KB以内のテキストファイルを選んでください。|Cole a resposta completa ou envie um arquivo de texto de até 500 KB.|Füge eine vollständige Antwort ein oder lade eine Textdatei bis 500 KB hoch.|답변 전체를 붙여넣거나 500 KB 이하 텍스트 파일을 올려 주세요.
Check the ingredient changes.|Revisa los cambios de ingredientes.|Controlla le modifiche agli ingredienti.|Vérifiez les changements d’ingrédients.|材料の変更点を確認してください。|Confira as alterações nos ingredientes.|Prüfe die Änderungen bei den Zutaten.|재료 변경 사항을 확인하세요.
Use each original row only once.|Usa cada fila original una sola vez.|Usa ogni riga originale una sola volta.|Utilisez chaque ligne d’origine une seule fois.|元の材料は各行1回だけ指定してください。|Use cada linha original só uma vez.|Jede Originalzeile nur einmal verwenden.|원래 재료의 각 행은 한 번만 사용하세요.
Choose a recreation or attempt for practice details.|Elige si lo preparaste o fue un intento.|Indica se hai rifatto il piatto o se era una prova.|Précisez si vous avez réussi le plat ou fait un essai.|調理メモには完成または試作の記録を選んでください。|Indique se fez o prato ou se foi uma tentativa.|Gib für Kochnotizen an, ob es geklappt hat oder ein Versuch war.|조리 메모는 완성 또는 시도 기록을 선택하세요.
""")
)

# Each option explains the deferred switch in the language the reader picked.
LANGUAGE_NEXT = {
    "zh-hans": "填写内容还在，下一页将使用中文。",
    "en": "Your entries are still here. The next page will be in English.",
    "es": "Tus datos siguen aquí. La próxima página estará en español.",
    "it": "Il testo è ancora qui. La prossima pagina sarà in italiano.",
    "fr": "Votre saisie reste ici. La prochaine page sera en français.",
    "ja": "入力内容はそのままです。次のページから日本語になります。",
    "pt": "Seu texto continua aqui. A próxima página estará em português.",
    "de": "Deine Eingaben bleiben hier. Die nächste Seite ist auf Deutsch.",
    "ko": "작성한 내용은 그대로예요. 다음 페이지부터 한국어로 표시돼요.",
}

READING.update(
    labels("""
Couldn’t switch languages. Your entries are still here.|No se pudo cambiar el idioma. Tus datos siguen aquí.|Cambio di lingua non riuscito. Il testo è ancora qui.|Changement de langue impossible. Votre saisie reste ici.|言語を変更できませんでした。入力内容はそのままです。|Não foi possível mudar o idioma. Seu texto continua aqui.|Sprachwechsel fehlgeschlagen. Deine Eingaben bleiben hier.|언어를 바꾸지 못했어요. 작성한 내용은 그대로예요.
""")
)

READING.update(
    labels("""
Shorten your search.|Acorta la búsqueda.|Abbrevia la ricerca.|Raccourcissez la recherche.|検索語を短くしてください。|Encurte a pesquisa.|Kürze den Suchtext.|검색어를 줄여 주세요.
Try fewer keywords.|Usa menos palabras.|Usa meno parole.|Essayez moins de mots.|検索語を減らしてください。|Use menos palavras.|Verwende weniger Suchbegriffe.|검색어 수를 줄여 주세요.
This topic is unavailable. Try a dish name.|Tema no disponible. Busca un plato.|Tema non disponibile. Cerca un piatto.|Thème indisponible. Cherchez un plat.|この特集は利用できません。料理名で検索してください。|Tema indisponível. Pesquise um prato.|Thema nicht verfügbar. Suche nach einem Gericht.|주제를 찾을 수 없어요. 요리 이름으로 검색해 보세요.
Add cooking details|Añadir detalles de preparación|Aggiungi dettagli sulla preparazione|Préciser la préparation|調理の詳細を追加|Adicionar detalhes do preparo|Zubereitung ergänzen|조리 정보 추가
Save|Guardar|Salva|Enregistrer|保存|Salvar|Speichern|저장
Cooking details|Detalles de preparación|Dettagli della preparazione|Détails de la préparation|調理の記録|Detalhes do preparo|Details zur Zubereitung|조리 기록
Our submissions|Nuestras publicaciones|I nostri contributi|Nos contributions|わが家の投稿|Nossas publicações|Unsere Beiträge|우리 가족의 게시물
Blocked families|Familias bloqueadas|Famiglie bloccate|Familles bloquées|ブロックした家族|Famílias bloqueadas|Blockierte Familien|차단한 가족
Recipe|Receta|Ricetta|Recette|レシピ|Receita|Rezept|레시피
Family memory|Recuerdo familiar|Ricordo di famiglia|Souvenir de famille|家族の思い出|Memória de família|Familienerinnerung|가족의 추억
Cooking letter|Carta de cocina|Lettera dalla cucina|Lettre de cuisine|台所からの便り|Carta da cozinha|Küchenbrief|요리 편지
Thank-you card|Tarjeta de agradecimiento|Biglietto di ringraziamento|Carte de remerciement|感謝のカード|Cartão de agradecimento|Dankeskarte|감사 카드
Submission|Publicación|Contributo|Publication|投稿|Publicação|Beitrag|게시물
Sharing paused|Publicación en pausa|Pubblicazione sospesa|Publication suspendue|公開保留中|Publicação suspensa|Veröffentlichung pausiert|공개 보류 중
Appeal received|Apelación recibida|Ricorso ricevuto|Recours reçu|異議申し立て受付済み|Recurso recebido|Einspruch eingegangen|이의 신청 접수됨
Priority review|Revisión prioritaria|Revisione prioritaria|Examen prioritaire|優先審査|Revisão prioritária|Vorrangige Prüfung|우선 검토
Reported|Denunciado|Segnalato|Signalé|通報あり|Denunciado|Gemeldet|신고됨
Changed or deleted|Modificado o eliminado|Modificato o eliminato|Modifié ou supprimé|変更または削除済み|Alterado ou excluído|Geändert oder gelöscht|변경 또는 삭제됨
Review queue|Pendiente de revisión|Da esaminare|En attente d’examen|審査待ち|Aguardando revisão|Zur Prüfung|검토 대기
Our family inbox|Buzón familiar|Posta di famiglia|Boîte familiale|家族の受信箱|Caixa de entrada da família|Familienpostfach|가족 우편함
Family correspondence|Correspondencia familiar|Corrispondenza tra famiglie|Courrier entre familles|家族間のやりとり|Correspondência entre famílias|Familienbriefwechsel|가족 간 편지
Request correspondence|Solicitar correspondencia privada|Chiedi di scriversi in privato|Demander à échanger en privé|手紙のやりとりを申し込む|Solicitar correspondência privada|Privaten Briefwechsel anfragen|비공개 편지 신청
You can write privately once the family accepts. They see only your public family name, this dish and the selected reason. Keep contact details out of your family name.|Podrás escribir en privado cuando la familia acepte. Solo verá el nombre público de tu familia, este plato y el motivo elegido. No incluyas datos de contacto en el nombre.|Potrai scrivere in privato dopo il consenso della famiglia. Vedrà solo il nome pubblico della tua famiglia, il piatto e il motivo scelto. Non inserire recapiti nel nome.|Une fois la demande acceptée, vous pourrez écrire en privé. La famille ne verra que votre nom de famille public, ce plat et le motif choisi. Évitez les coordonnées dans le nom.|相手の同意後に手紙を書けます。申請では公開中の家族名、この料理、選んだ理由だけが相手に表示されます。家族名に連絡先を入れないでください。|Você poderá escrever em privado quando a família aceitar. Ela verá apenas o nome público da sua família, este prato e o motivo escolhido. Não inclua contatos no nome.|Nach Zustimmung könnt ihr euch privat schreiben. Die Familie sieht nur euren öffentlichen Familiennamen, das Gericht und den gewählten Grund. Lasst Kontaktdaten im Namen weg.|상대 가족이 동의하면 비공개 편지를 쓸 수 있어요. 신청 시 공개 가족 이름, 이 요리, 선택한 이유만 보여요. 가족 이름에 연락처를 넣지 마세요.
""")
)

READING.update(labels(ARCHIVE_LABELS))
READING.update(labels(DELETE_LABELS))
READING.update(labels(EDITOR_LABELS))
READING.update(labels(ERROR_LABELS))
READING.update(labels(INTERFACE_LABELS))
READING[
    "One per line · ingredient | amount | unit | original words | basis (measured or estimated)"
] = MANUAL_INGREDIENTS
READING.update(labels(READER_LABELS))
READING.update(labels(RETURN_LABELS))
READING.update(labels(STORY_LABELS))

READING.update(
    labels("""
Family favourites|Los platos de casa|I piatti di casa|Les plats de famille|わが家の自慢料理|Pratos de família|Familienlieblinge|우리 집 자랑 요리
Record our dish|Anotar el nuestro|Scrivi il nostro|Noter le nôtre|うちの料理を記録|Anotar o nosso|Unser Gericht notieren|우리 집 요리 기록
Browse family dishes|Ver recetas de otras familias|Sfoglia le ricette di famiglia|Voir les recettes des familles|みんなの家庭料理を見る|Ver receitas de outras famílias|Familienrezepte entdecken|다른 집 요리 보기
Clear filters|Quitar filtros|Rimuovi filtri|Effacer les filtres|絞り込みを解除|Limpar filtros|Filter löschen|필터 지우기
Record your first dish|Anota tu primer plato|Annota il primo piatto|Noter mon premier plat|最初の料理を記録|Anote seu primeiro prato|Erstes Gericht festhalten|첫 요리 기록하기
Album settings|Ajustes del álbum|Impostazioni album|Réglages de l’album|アルバム設定|Configurações do álbum|Albumeinstellungen|앨범 설정
My account|Mi cuenta|Il mio account|Mon compte|マイアカウント|Minha conta|Mein Konto|내 계정
No sent letters yet.|Todavía no has enviado cartas.|Non hai ancora inviato lettere.|Aucune lettre envoyée.|送った手紙はまだありません。|Nenhuma carta enviada.|Noch keine Briefe verschickt.|아직 보낸 편지가 없어요.
Edit latest version|Editar última versión|Modifica l’ultima versione|Modifier la dernière version|最新版を編集|Editar a última versão|Letzte Fassung bearbeiten|최신 버전 수정
No need to know how to cook. If they say “a handful”, write that down.|No hace falta saber cocinar. Si te dicen «un puñado», anota eso.|Non serve saper cucinare. Se dicono «una manciata», scrivi così.|Pas besoin de savoir cuisiner. Si on vous dit « une poignée », notez-le tel quel.|料理ができなくても大丈夫。「ひとつかみ」はそのまま残せます。|Não é preciso saber cozinhar. Se disserem “um punhado”, anote assim.|Du musst nicht kochen können. „Eine Handvoll“ kannst du genau so notieren.|요리를 몰라도 돼요. 한 줌이라고 하시면 그대로 적으세요.
Preview without an account. Create an album when you want to save.|Puedes revisar sin registrarte. Crea un álbum para guardar.|Puoi controllare senza registrarti. Crea un album quando vuoi salvare.|Aperçu sans compte. Créez un album au moment d’enregistrer.|登録なしで確認できます。保存するときにアルバムを作りましょう。|Veja sem cadastro. Crie um álbum quando quiser guardar.|Vorschau ohne Konto. Leg erst zum Speichern ein Album an.|가입 없이 미리 볼 수 있어요. 저장할 때 앨범을 만드세요.
Show off our dish|Lucir nuestro plato|Mostra il nostro piatto|Montrer notre plat|わが家の料理を自慢|Mostrar nosso prato|Unser Gericht zeigen|우리 요리 자랑
Make the cook’s poster|Crear el cartel del chef|Crea il poster per chi cucina|Créer l’affiche du chef|作った人のポスターを作成|Criar pôster para quem cozinha|Poster für den Koch gestalten|요리한 분의 포스터 만들기
Cook’s poster|Cartel del chef|Poster di chi cucina|Affiche du chef|作った人のポスター|Pôster de quem cozinha|Küchenposter|요리한 분의 포스터
Preview the cook’s poster|Ver el cartel del chef|Anteprima del poster|Aperçu de l’affiche|ポスターを確認|Prévia do pôster|Poster ansehen|포스터 미리 보기
Publish this poster|Publicar este cartel|Pubblica il poster|Publier cette affiche|このポスターを公開|Publicar este pôster|Poster veröffentlichen|이 포스터 공개
Add a clarification or safety note|Añadir una aclaración o aviso de seguridad|Aggiungi un chiarimento o un’avvertenza|Ajouter une précision ou une consigne de sécurité|補足や安全上の注意を書く|Adicionar esclarecimento ou aviso de segurança|Ergänzung oder Sicherheitshinweis|설명이나 안전 안내 추가
Keep their voice, too|Guarda también su voz|Conserva anche la voce|Garder aussi sa voix|声も残しておこう|Guarde também a voz|Auch die Stimme bewahren|목소리도 간직하세요
""")
)
