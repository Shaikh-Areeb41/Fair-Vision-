/* English and Urdu. The Urdu was written by an AI and needs review by a native speaker before release. */
import { createContext, useContext } from 'react'

const en = {
  question: 'Does your model treat people the same?',
  lead: 'Change one thing about each applicant and see whose answer changes.',
  trySample: 'Investigate 600 sample loans', chooseCsv: 'Choose a CSV', drop: 'Drop a CSV anywhere', synthetic: 'Open source. The sample is synthetic, with planted bias.',
  recent: 'Recent checks', working: 'Working…',
  before: 'Before I start, is this right?', outcomeColumn: 'Decision column', positive: 'Value that means yes', negative: 'Value that means no',
  compareColumn: 'Compare groups in', groupA: 'First group', groupB: 'Second group', cutoff: 'Split at this number (first group is this or more)',
  legit: 'Fair grounds for a decision', others: 'Also test as possible stand-ins', repaidColumn: 'Was it repaid? (optional)', repaidYes: 'Value that means repaid', notGiven: 'Not in this file', pause: 'Pause', resume: 'Continue', replay: 'Replay', margin: 'Smallest gap that matters, in points',
  modelTitle: 'Your model', modelNone: 'I only have past decisions', modelSample: 'The sample model', modelUrl: 'A scoring address on this computer',
  merge: 'Also count these spellings as the same group', consent: 'Send the above to {name}. Without this, no language model is used.', yes: 'Yes, investigate', cancel: 'Cancel',
  investigation: 'Investigation', stop: 'Stop', previous: 'Previous step', next: 'Next step', added: 'Added by FairVision', running: 'Testing…',
  past: 'As decided', flip: 'Flip {column}', hide: 'Hide {column}', fairer: 'Fairer model', views: 'Model view', asModel: 'Model’s answers',
  approved: 'Approved', declined: 'Declined', changedN: '{n} changed answer', noneChanged: 'None changed', selectApplicant: '{group}, {outcome}: select an applicant',
  applicant: 'Applicant {n}', close: 'Close', recorded: 'As recorded', answer: 'The model says', flipped: 'With {column} flipped', unknown: 'Unknown', values: 'Their record',
  noWhy: 'FairVision cannot say what moved this score, so it shows only the answers.',
  showing: '{a}: {ka} of {na} approved. {b}: {kb} of {nb} approved.', changedAll: '{n} answers differ in this view.', heldOut: 'Counted on {n} people not used to build this model.',
  changeModel: 'Change the model', usesGender: 'Uses gender', usesSim: 'Uses SIM ownership', flipAll: 'Flip everyone’s gender', loans: 'Loans to give',
  decisionsOnly: 'Only past decisions were given, so there is no model to change or flip.', yourModel: 'Switches are only available for the sample model.',
  strengthTitle: 'Same {column}, same answer?', strengthLead: 'Approval rate from lowest to highest, with 95% ranges.', lowest: 'Lowest', highest: 'Highest', band: 'Band {n}',
  costTitle: 'What does fairness cost?', costUnpaid: 'Gap against unpaid loans. A line is a range: repayment is unknown for people never funded.', costAgree: 'Gap against disagreement with past decisions.',
  noGapAxis: 'No gap', widerGap: 'Wider gap', costNone: 'No alternative model could be built from this data.', unpaid: '{a} to {b} unpaid', differs: '{a} differ',
  unfair: 'Unfair treatment found', nogap: 'No meaningful gap found', unsure: 'Not enough data',
  sayFlip: 'Changing only {column} changes the answer for {n} of {total} people.', sayLower: '{group} were approved less often.', saySimilar: 'Similar {group} were approved less often.',
  sayModelLower: 'The model approves {group} less often.', sayModelSimilar: 'The model approves similar {group} less often.',
  sayNoGap: 'No meaningful gap was found between the groups.', sayUnsure: 'There is not enough data to say whether the groups are treated the same.',
  small: 'A group has fewer than 30 people, so no conclusion is drawn from it.', explained: 'The rates differ, but not clearly among people who are alike. Check whether those grounds are fair.',
  notes: 'Assistant’s notes', noAgent: 'The language model was unavailable, so the fixed set of tests ran instead.',
  stopped: 'You stopped this check', stoppedBody: 'The steps above ran. No verdict was reached.', failed: 'The check could not finish',
  actions: 'Actions', search: 'What do you want to do?', noMatch: 'No action matches.', record: 'Record decision', which: 'Which model should decide from now on?',
  keepNow: 'Keep the current one', yourName: 'Your name', reason: 'Reason', need: 'Add your name and a reason. Both go on the record.', saved: 'Decision recorded.',
  openRecord: 'Download record (HTML)', openJson: 'Download record (JSON)', theme: 'Switch theme', restart: 'Start again', remove: 'Delete this check and its file', confirmRemove: 'Delete this check and its file? This cannot be undone.',
  wrong_type: 'That is not a CSV file', wrong_typeBody: 'FairVision reads CSV files only.', unreadable: 'The file could not be read', unreadableBody: 'Check that it is UTF-8 text with a header row and at least one row.',
  no_group: 'No usable group column', no_groupBody: 'FairVision needs a yes/no decision column and another column that splits people into groups.',
  group_value: 'The setup does not match the file', model_failed: 'The model did not connect', model_failedBody: 'It must run on this computer and return one answer per row.',
  too_large: 'The file is too large', too_largeBody: 'The limit is 200 MB.', not_found: 'That check does not exist', not_foundBody: 'It may have been deleted.',
  offline: 'The FairVision server is not answering', offlineBody: 'Check that it is running, then try again.', origin: 'Request refused', consent_required: 'Consent is needed',
  stepcompare_rates: 'Compare approvals', stepflip_field: 'Flip and rescore', stepmatch_people: 'Compare similar people', stepfind_proxies: 'Look for stand-ins',
  stepneutralise_feature: 'Neutralise a column', steptry_alternatives: 'Test fairer models', stepdescribe_data: 'Read the data',
  outRates: '{a}: {ka} of {na} approved. {b}: {kb} of {nb}.', outFlip: '{n} of {total} answers change.', outMatch: '{n} people had a match, {m} did not.', outGap: 'Gap among them: {gap} points.',
  outProxy: '{columns} best predicts the group (score {auc}, where 0.50 is chance).', outNeutral: '{column}: the gap changes by {gap} points.', outAlt: '{n} models compared. Smallest gap: {gap} points.',
}
type Key = keyof typeof en

const ur: Record<Key, string> = {
  question: 'کیا آپ کا ماڈل سب کے ساتھ ایک جیسا سلوک کرتا ہے؟', lead: 'ہر درخواست گزار کی ایک بات بدلیں اور دیکھیں کس کا فیصلہ بدلتا ہے۔',
  trySample: '600 نمونہ قرضوں کی جانچ کریں', chooseCsv: 'CSV فائل چنیں', drop: 'CSV فائل کہیں بھی چھوڑ دیں', synthetic: 'اوپن سورس۔ نمونہ مصنوعی ہے اور اس میں تعصب جان بوجھ کر رکھا گیا ہے۔',
  recent: 'حالیہ جانچیں', working: 'کام جاری ہے…',
  before: 'شروع کرنے سے پہلے، کیا یہ درست ہے؟', outcomeColumn: 'فیصلے کا کالم', positive: 'وہ قدر جس کا مطلب ہاں ہے', negative: 'وہ قدر جس کا مطلب نہیں ہے',
  compareColumn: 'گروہوں کا موازنہ اس کالم سے', groupA: 'پہلا گروہ', groupB: 'دوسرا گروہ', cutoff: 'اس عدد پر تقسیم کریں (پہلا گروہ اس سے برابر یا زیادہ)',
  legit: 'فیصلے کی جائز بنیادیں', others: 'ممکنہ متبادل نشانیوں کے طور پر بھی جانچیں', repaidColumn: 'کیا ادائیگی ہوئی؟ (اختیاری)', repaidYes: 'وہ قدر جس کا مطلب ادا شدہ ہے', notGiven: 'اس فائل میں نہیں', pause: 'وقفہ', resume: 'جاری رکھیں', replay: 'دوبارہ چلائیں', margin: 'سب سے چھوٹا قابلِ توجہ فرق (پوائنٹس)',
  modelTitle: 'آپ کا ماڈل', modelNone: 'میرے پاس صرف پرانے فیصلے ہیں', modelSample: 'نمونہ ماڈل', modelUrl: 'اس کمپیوٹر پر اسکورنگ کا پتہ',
  merge: 'ان ہجوں کو بھی اسی گروہ میں شمار کریں', consent: 'اوپر دی گئی معلومات {name} کو بھیجیں۔ اس کے بغیر کوئی لینگویج ماڈل استعمال نہیں ہوگا۔', yes: 'ہاں، جانچ کریں', cancel: 'منسوخ',
  investigation: 'تفتیش', stop: 'روکیں', previous: 'پچھلا قدم', next: 'اگلا قدم', added: 'FairVision نے شامل کیا', running: 'جانچ جاری ہے…',
  past: 'اصل فیصلے', flip: '{column} بدلیں', hide: '{column} چھپائیں', fairer: 'منصفانہ ماڈل', views: 'ماڈل کا منظر', asModel: 'ماڈل کے جوابات',
  approved: 'منظور', declined: 'مسترد', changedN: '{n} کا جواب بدلا', noneChanged: 'کوئی تبدیلی نہیں', selectApplicant: '{group}، {outcome}: درخواست گزار چنیں',
  applicant: 'درخواست گزار {n}', close: 'بند کریں', recorded: 'ریکارڈ کے مطابق', answer: 'ماڈل کا جواب', flipped: '{column} بدلنے پر', unknown: 'معلوم نہیں', values: 'ان کا ریکارڈ',
  noWhy: 'FairVision نہیں بتا سکتا کہ اس اسکور پر کس چیز کا اثر ہوا، اس لیے صرف جوابات دکھائے گئے ہیں۔',
  showing: '{a}: {na} میں سے {ka} منظور۔ {b}: {nb} میں سے {kb} منظور۔', changedAll: 'اس منظر میں {n} جواب مختلف ہیں۔', heldOut: '{n} ایسے لوگوں پر شمار جو ماڈل بنانے میں استعمال نہیں ہوئے۔',
  changeModel: 'ماڈل بدلیں', usesGender: 'صنف استعمال کرتا ہے', usesSim: 'سم کی ملکیت استعمال کرتا ہے', flipAll: 'سب کی صنف بدلیں', loans: 'دیے جانے والے قرضے',
  decisionsOnly: 'صرف پرانے فیصلے دیے گئے ہیں، اس لیے بدلنے کے لیے کوئی ماڈل نہیں۔', yourModel: 'سوئچ صرف نمونہ ماڈل کے لیے دستیاب ہیں۔',
  strengthTitle: 'ایک جیسا {column}، ایک جیسا جواب؟', strengthLead: 'کم ترین سے بلند ترین تک منظوری کی شرح، 95% حدود کے ساتھ۔', lowest: 'کم ترین', highest: 'بلند ترین', band: 'حصہ {n}',
  costTitle: 'انصاف کی قیمت کیا ہے؟', costUnpaid: 'فرق اور غیر ادا شدہ قرضے۔ لکیر ایک حد ہے: جنہیں قرض نہیں ملا ان کی ادائیگی معلوم نہیں۔', costAgree: 'فرق اور پرانے فیصلوں سے اختلاف۔',
  noGapAxis: 'کوئی فرق نہیں', widerGap: 'زیادہ فرق', costNone: 'اس ڈیٹا سے کوئی متبادل ماڈل نہیں بن سکا۔', unpaid: '{a} سے {b} غیر ادا شدہ', differs: '{a} مختلف',
  unfair: 'غیر منصفانہ سلوک پایا گیا', nogap: 'کوئی قابلِ ذکر فرق نہیں ملا', unsure: 'ڈیٹا ناکافی ہے',
  sayFlip: 'صرف {column} بدلنے سے {total} میں سے {n} لوگوں کا جواب بدل جاتا ہے۔', sayLower: '{group} کو کم منظوری ملی۔', saySimilar: 'ایک جیسے حالات والے {group} کو کم منظوری ملی۔',
  sayModelLower: 'ماڈل {group} کو کم منظور کرتا ہے۔', sayModelSimilar: 'ماڈل ایک جیسے حالات والے {group} کو کم منظور کرتا ہے۔',
  sayNoGap: 'گروہوں کے درمیان کوئی قابلِ ذکر فرق نہیں ملا۔', sayUnsure: 'یہ کہنے کے لیے ڈیٹا ناکافی ہے کہ دونوں گروہوں سے ایک جیسا سلوک ہوتا ہے۔',
  small: 'ایک گروہ میں 30 سے کم لوگ ہیں، اس لیے اس سے کوئی نتیجہ نہیں نکالا گیا۔', explained: 'شرحیں مختلف ہیں، مگر ایک جیسے لوگوں میں فرق واضح نہیں۔ دیکھیں کہ وہ بنیادیں جائز ہیں یا نہیں۔',
  notes: 'معاون کے نوٹس', noAgent: 'لینگویج ماڈل دستیاب نہیں تھا، اس لیے مقررہ ٹیسٹ چلائے گئے۔',
  stopped: 'آپ نے یہ جانچ روک دی', stoppedBody: 'اوپر کے قدم مکمل ہوئے۔ کوئی فیصلہ نہیں ہوا۔', failed: 'جانچ مکمل نہ ہو سکی',
  actions: 'اقدامات', search: 'آپ کیا کرنا چاہتے ہیں؟', noMatch: 'کوئی اقدام نہیں ملا۔', record: 'فیصلہ درج کریں', which: 'آئندہ کون سا ماڈل فیصلہ کرے؟',
  keepNow: 'موجودہ ماڈل رکھیں', yourName: 'آپ کا نام', reason: 'وجہ', need: 'اپنا نام اور وجہ لکھیں۔ دونوں ریکارڈ پر جائیں گے۔', saved: 'فیصلہ درج ہو گیا۔',
  openRecord: 'ریکارڈ ڈاؤن لوڈ کریں (HTML)', openJson: 'ریکارڈ ڈاؤن لوڈ کریں (JSON)', theme: 'تھیم بدلیں', restart: 'دوبارہ شروع کریں', remove: 'یہ جانچ اور اس کی فائل حذف کریں', confirmRemove: 'یہ جانچ اور اس کی فائل حذف کریں؟ اسے واپس نہیں لایا جا سکتا۔',
  wrong_type: 'یہ CSV فائل نہیں ہے', wrong_typeBody: 'FairVision صرف CSV فائلیں پڑھتا ہے۔', unreadable: 'فائل پڑھی نہیں جا سکی', unreadableBody: 'دیکھیں کہ یہ UTF-8 متن ہے، عنوان کی قطار اور کم از کم ایک قطار کے ساتھ۔',
  no_group: 'گروہ کا کوئی قابلِ استعمال کالم نہیں', no_groupBody: 'ہاں/نہیں فیصلے کا کالم اور لوگوں کو گروہوں میں بانٹنے والا ایک اور کالم درکار ہے۔',
  group_value: 'ترتیب فائل سے میل نہیں کھاتی', model_failed: 'ماڈل سے رابطہ نہیں ہوا', model_failedBody: 'اسے اسی کمپیوٹر پر چلنا اور ہر قطار کا ایک جواب دینا چاہیے۔',
  too_large: 'فائل بہت بڑی ہے', too_largeBody: 'حد 200 ایم بی ہے۔', not_found: 'یہ جانچ موجود نہیں', not_foundBody: 'شاید اسے حذف کر دیا گیا ہے۔',
  offline: 'FairVision سرور جواب نہیں دے رہا', offlineBody: 'دیکھیں کہ وہ چل رہا ہے، پھر دوبارہ کوشش کریں۔', origin: 'درخواست مسترد', consent_required: 'اجازت درکار ہے',
  stepcompare_rates: 'منظوریوں کا موازنہ', stepflip_field: 'بدل کر دوبارہ جانچیں', stepmatch_people: 'ایک جیسے لوگوں کا موازنہ', stepfind_proxies: 'متبادل نشانیاں تلاش کریں',
  stepneutralise_feature: 'ایک کالم کو بے اثر کریں', steptry_alternatives: 'منصفانہ ماڈل آزمائیں', stepdescribe_data: 'ڈیٹا پڑھیں',
  outRates: '{a}: {na} میں سے {ka} منظور۔ {b}: {nb} میں سے {kb}۔', outFlip: '{total} میں سے {n} جواب بدلتے ہیں۔', outMatch: '{n} لوگوں کا جوڑ ملا، {m} کا نہیں۔', outGap: 'ان میں فرق: {gap} پوائنٹس۔',
  outProxy: '{columns} سے گروہ کا سب سے بہتر اندازہ ہوتا ہے (اسکور {auc}، جہاں 0.50 اتفاق ہے)۔', outNeutral: '{column}: فرق میں {gap} پوائنٹس کی تبدیلی۔', outAlt: '{n} ماڈلز کا موازنہ۔ سب سے چھوٹا فرق: {gap} پوائنٹس۔',
}

/* Fixed sentences the server uses in no-AI mode. Anything else is a language model's own wording. */
const reasons: Record<string, string> = {
  'Start with what happened.': 'پہلے دیکھیں کہ کیا ہوا۔', 'Change only that and rescore.': 'صرف وہی بدلیں اور دوبارہ جانچیں۔', 'Compare people who are alike.': 'ایک جیسے لوگوں کا موازنہ کریں۔',
  'Test what predicts the group.': 'دیکھیں کس چیز سے گروہ کا اندازہ ہوتا ہے۔', 'Compare candidates on unseen rows.': 'نئے لوگوں پر ماڈلز کا موازنہ کریں۔', 'Added by FairVision.': 'FairVision نے شامل کیا۔',
}

export type Lang = 'en' | 'ur'
export const LangContext = createContext<Lang>('en')
export function translate(lang: Lang, key: Key, params: Record<string, string | number> = {}): string {
  return (lang === 'ur' ? ur : en)[key].replace(/\{(\w+)\}/g, (_, k) => String(params[k] ?? ''))
}
export const known = (key: string): key is Key => key in en
export const reasonText = (lang: Lang, text: string) => (lang === 'ur' ? reasons[text] ?? text : text)
export function useT() {
  const lang = useContext(LangContext)
  return Object.assign((key: Key, params?: Record<string, string | number>) => translate(lang, key, params), { lang })
}
