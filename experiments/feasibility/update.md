# تحليل رسالة التحديث الإجباري

- قراءة فقط · لا تعديل · لا تغيير إعدادات

## ١) نصوص التحديث في التعريب
- نصوص تطابق «تحديث» + (متجر/أحدث/إصدار): 12
  - key `563`: `يرجى التحديث إلى أحدث إصدار للمشاركة في حدث {0}. اضغط على تأكيد للانتقال إلى متجر التطبيقات.`
    - en: `Please update to the latest version to participate in the {0} event. Tap Confirm to go to the app store.`
  - key `8055`: `[يرجى تحديث هذا الإصدار لعرض الرسالة]`
    - en: `[Please upgrade this version to see the message]`
  - key `31225`: `1. يمكن تحديث متجر الإبحار يدويًا مرة واحدة يوميًا مجانًا. تتطلب التحديثات الإضافية إنفاق الياقوت.
2. كلما زاد عدد مرات التحديث في اليوم، ارتفعت تكلفة الياقوت. وقد يمنح كل تحديث فرصة للحصول على مواد ن`
    - en: `1. The Voyage Shop can be manually refreshed once per day for free. Further refreshes cost Rubies.
2. The more times you refresh in a day, the higher the cost in Rubies. Each refre`
  - key `31273`: `لم يعد هذا العنصر متاحا. يرجى تحديث المتجر.`
    - en: `This item is no longer available. Please refresh the shop.`
  - key `33205`: `عزيزي الناجي، مع هذا التحديث، قدمنا ميزة [الآثار المفقودة] الجديدة كليًا. ولضمان عدم تفويتك لها، نعيد إصدار الآثار المفقودة التي كانت تسقط سابقًا عند ترقية أثاث المباني في الملجأ.
المكافآت موضحة أدناه`
    - en: `Dear Survivor, with this update, we've introduced the brand-new [Lost Relics] feature. To ensure you don't miss out, we are reissuing Lost Relics that were previously dropped when `
  - key `33606`: `عزيزي الناجي، يتوفر الآن إصدار جديد كليًا!
لضمان أفضل تجربة لعب، يُرجى التحديث إلى أحدث إصدار لمواصلة اللعب!`
    - en: `Dear Survivor, a brand-new version is now available!
To ensure the best gaming experience, please update to the latest version to continue playing!`
  - key `33849`: `تم تحديث متجر التجارة`
    - en: `Trade Store Refreshed`
  - key `33869`: `سيصلك إشعار عند تحديث متجر التجارة.`
    - en: `You'll be notified when the Trade Store refreshes.`
  - key `33889`: `تم تحديث متجر التجارة. لا تفوت الخصومات الكبيرة!`
    - en: `The Trade Store refreshed. Don't miss those big discounts!`
  - key `50451`: `[دليل المهمات]
1. أرسل الأبطال لتنفيذ التكليفات السرية. كل مهمة تستغرق بعضا من الوقت، ويتم منح المكافآت عند الإتمام.
2. تتكون المهمات من 5 مستويات صعوبة، وتزداد مع مستوى المنارة. كلما ارتفع المستوى، ز`
    - en: `[Mission Guide]
1. Dispatch heroes to carry out secret commissions. Each mission takes time, and rewards will be granted upon completion.
2. The missions have 5 difficulty stars, i`
  - key `51102`: `يمكنك الحصول على أحدث تحديثات اللعبة أولًا ومشاركة تجربتك مع اللاعبين من جميع أنحاء العالم! كما تنتظرك مجموعة متنوعة من فعاليات المجتمع الشيقة والمكافآت الحصرية! تابع أيًا من حسابات مجتمعنا لتحصل على `
    - en: `You can get the latest game updates first and share your gaming experience with players worldwide! There are also a variety of exciting community events and exclusive rewards waiti`
  - key `57557`: `1. استخدم عملات المجد لاستبدال العناصر النادرة في متجر الاستبدال.
2. لا يتم تحديث العناصر في المتجر خلال الحدث. تتم إعادة تعيين المتجر عند بدء كل حدث.`
    - en: `1. Use Glory Tokens to redeem rare items in the Exchange Shop.
2. Items in the shop do not refresh during the event. The shop resets when each event begins.`

## ٢) من يفتحها؟ بحث في وحدات Lua
  - لا إشارة إلى منطق التحديث في Lua ⇒ يقع في طبقة C#.
