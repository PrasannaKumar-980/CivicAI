export const SCHEME_CATEGORIES = [
  { id: 'Agriculture', icon: '🌾', labelEn: 'AGRICULTURE', labelTe: 'వ్యవసాయం', badgeCount: 48 },
  { id: 'Education', icon: '🏫', labelEn: 'EDUCATION', labelTe: 'విద్య', badgeCount: 36 },
  { id: 'Health', icon: '🏥', labelEn: 'HEALTH', labelTe: 'ఆరోగ్యం', badgeCount: 29 },
  { id: 'Housing', icon: '🏠', labelEn: 'HOUSING', labelTe: 'గృహ నిర్మాణం', badgeCount: 22 },
  { id: 'Women & Child', icon: '👩', labelEn: 'WOMEN & CHILD', labelTe: 'మహిళలు & శిశు సంక్షేమం', badgeCount: 41 },
  { id: 'Fisheries', icon: '🐟', labelEn: 'FISHERIES', labelTe: 'మత్స్య సంపద', badgeCount: 17 },
  { id: 'Energy', icon: '⚡', labelEn: 'ENERGY', labelTe: 'శక్తి & గ్యాస్', badgeCount: 13 },
  { id: 'Labour & Jobs', icon: '👷', labelEn: 'LABOUR & JOBS', labelTe: 'ఉపాధి & నైపుణ్యం', badgeCount: 31 },
  { id: 'Handlooms', icon: '🧵', labelEn: 'HANDLOOMS', labelTe: 'చేనేత', badgeCount: 11 },
  { id: 'Finance & MSME', icon: '🏦', labelEn: 'FINANCE & MSME', labelTe: 'ఆర్థిక & MSME', badgeCount: 19 },
  { id: 'Differently Abled', icon: '🦯', labelEn: 'DIFFERENTLY ABLED', labelTe: 'దివ్యాంగుల సంక్షేమం', badgeCount: 9 },
  { id: 'Senior Citizens', icon: '👴', labelEn: 'SENIOR CITIZENS', labelTe: 'వృద్ధాప్య పెన్షన్లు', badgeCount: 8 },
]

export const QUICK_CATEGORY_TAGS = [
  { labelEn: 'Agriculture', labelTe: 'వ్యవసాయం', category: 'Agriculture' },
  { labelEn: 'Education', labelTe: 'విద్య', category: 'Education' },
  { labelEn: 'Housing', labelTe: 'గృహం', category: 'Housing' },
  { labelEn: 'Health', labelTe: 'ఆరోగ్యం', category: 'Health' },
  { labelEn: 'Women Welfare', labelTe: 'మహిళా సంక్షేమం', category: 'Women & Child' },
  { labelEn: 'Fishermen', labelTe: 'మత్స్యకారులు', category: 'Fisheries' },
  { labelEn: 'Weavers', labelTe: 'చేనేత', category: 'Handlooms' },
  { labelEn: 'Old Age Pension', labelTe: 'వృద్ధాప్య పెన్షన్', category: 'Senior Citizens' },
  { labelEn: 'MSME & Loans', labelTe: 'రుణాలు & MSME', category: 'Finance & MSME' },
]

export const SCHEME_BILINGUAL_META = {
  'YSR Rythu Bharosa - PM Kisan': {
    nameTe: 'వైఎస్ఆర్ రైతు భరోసా — పీఎం కిసాన్',
    descriptionTe:
      'అర్హులైన రైతు కుటుంబాలకు పంట పెట్టుబడి, విత్తనాలు మరియు ఎరువుల ఖర్చుల కోసం సంవత్సరానికి రూ. 13,500 ఆర్థిక సహాయం.',
    benefit: '₹13,500 / yr',
    beneficiaries: '51L+',
    ministry: 'Agri & Farmers Welfare',
    ministryTe: 'వ్యవసాయ శాఖ',
    tagsEn: ['Agriculture', 'State Scheme', 'All Farmers', 'Open'],
    tagsTe: ['వ్యవసాయం', 'రాష్ట్ర పథకం', 'రైతులందరికీ', 'అందుబాటులో'],
  },
  'Dr. YSR Aarogyasri Health Care Trust': {
    nameTe: 'డా. వైఎస్ఆర్ ఆరోగ్యశ్రీ ఆరోగ్య పథకం',
    descriptionTe:
      'నెట్‌వర్క్ ఆసుపత్రులలో ప్రతి కుటుంబానికి సంవత్సరానికి రూ. 25 లక్షల వరకు నగదు రహిత వైద్య చికిత్స.',
    benefit: '₹25 Lakh / yr',
    beneficiaries: '1.4 Cr+',
    ministry: 'Health & Family Welfare',
    ministryTe: 'వైద్య & ఆరోగ్య శాఖ',
  },
  'Jagananna Amma Vodi / Thalliki Vandanam': {
    nameTe: 'అమ్మ ఒడి / తల్లికి వందనం',
    descriptionTe:
      '1 నుండి 12వ తరగతి వరకు చదువుతున్న పిల్లల చదువుకు మద్దతుగా తల్లులకు వార్షిక ఆర్థిక సహాయం.',
    benefit: '₹15,000 / yr',
    beneficiaries: '43L+',
    ministry: 'School Education',
    ministryTe: 'పాఠశాల విద్యా శాఖ',
  },
  'Jagananna Vidya Deevena (RTF)': {
    nameTe: 'విద్యా దీవెన (పూర్తి ఫీజు రీయింబర్స్‌మెంట్)',
    descriptionTe:
      'ఐటీఐ, పాలిటెక్నిక్, డిగ్రీ మరియు పీజీ విద్యార్థుల పూర్తి ట్యూషన్ ఫీజు తల్లుల ఖాతాలలో జమ.',
    benefit: '100% Tuition Fee',
    beneficiaries: '11L+',
    ministry: 'Higher Education',
    ministryTe: 'ఉన్నత విద్యా శాఖ',
  },
  'NTR Bharosa Social Security Pension': {
    nameTe: 'ఎన్టీఆర్ భరోసా సామాజిక భద్రతా పెన్షన్',
    descriptionTe:
      'వృద్ధులు, వితంతువులు, చేనేత కార్మికులకు నెలకు రూ. 4,000 మరియు దివ్యాంగులకు రూ. 6,000 – రూ. 15,000 పెన్షన్.',
    benefit: '₹4,000+ / mo',
    beneficiaries: '64L+',
    ministry: 'SERP / Social Welfare',
    ministryTe: 'గ్రామీణ పేదరిక నిర్మూలన',
  },
  'YSR Housing / PMAY-G Rural & Urban Housing': {
    nameTe: 'పేదలందరికీ ఇళ్లు / PMAY గృహ నిర్మాణ పథకం',
    descriptionTe:
      'ఇల్లు లేని పేద కుటుంబాలకు పక్కా ఇళ్లు నిర్మించుకోవడానికి ఆర్థిక సహాయం మరియు ఇంటి స్థలం.',
    benefit: '₹1.8L – ₹2.5L',
    beneficiaries: '30L+',
    ministry: 'Housing Department',
    ministryTe: 'గృహ నిర్మాణ శాఖ',
  },
  'YSR Kapu Nestham / Women Welfare Support': {
    nameTe: 'మహిళా సంక్షేమ & జీవనోపాధి ఆర్థిక సహాయం',
    descriptionTe:
      '45 నుండి 60 సంవత్సరాల వయస్సు గల అర్హులైన మహిళలకు స్వయం ఉపాధి కోసం సంవత్సరానికి రూ. 15,000 సహాయం.',
    benefit: '₹15,000 / yr',
    beneficiaries: '3.5L+',
    ministry: 'BC / Women Welfare',
    ministryTe: 'మహిళా & సంక్షేమ శాఖ',
  },
  'YSR Matsyakara Bharosa': {
    nameTe: 'మత్స్యకార భరోసా',
    descriptionTe:
      'వేట నిషేధ సమయంలో మత్స్యకార కుటుంబాలకు సంవత్సరానికి రూ. 10,000 ఆర్థిక సహాయం మరియు డీజిల్ సబ్సిడీ.',
    benefit: '₹10,000 / yr',
    beneficiaries: '1.2L+',
    ministry: 'Fisheries Department',
    ministryTe: 'మత్స్య శాఖ',
  },
  'Deepam 2.0 Free LPG Cylinder Scheme': {
    nameTe: 'దీపం 2.0 ఉచిత గ్యాస్ సిలిండర్ పథకం',
    descriptionTe:
      'అర్హులైన తెల్ల రేషన్ కార్డు కుటుంబాలకు సంవత్సరానికి 3 ఉచిత వంట గ్యాస్ సిలిండర్లు (DBT ద్వారా రీయింబర్స్‌మెంట్).',
    benefit: '3 Free Cylinders / yr',
    beneficiaries: '1 Cr+',
    ministry: 'Civil Supplies',
    ministryTe: 'పౌర సరఫరాల శాఖ',
  },
  'AP Skill Development & Youth Employment': {
    nameTe: 'AP నైపుణ్యాభివృద్ధి & యువత ఉపాధి పథకం',
    descriptionTe:
      'నిరుద్యోగ యువతకు ఉచిత సాంకేతిక శిక్షణ, సర్టిఫికేషన్ మరియు ఉద్యోగ అవకాశాలు.',
    benefit: 'Free Training + Jobs',
    beneficiaries: '5L+',
    ministry: 'APSSDC',
    ministryTe: 'నైపుణ్యాభివృద్ధి సంస్థ',
  },
  'YSR Nethanna Nestham (Handloom Weavers)': {
    nameTe: 'నేతన్న నేస్తం (చేనేత కార్మికుల పథకం)',
    descriptionTe:
      'సొంత మగ్గం ఉన్న ప్రతి చేనేత కుటుంబానికి మగ్గాల ఆధునీకరణ కోసం సంవత్సరానికి రూ. 24,000 ఆర్థిక సహాయం.',
    benefit: '₹24,000 / yr',
    beneficiaries: '85K+',
    ministry: 'Handlooms & Textiles',
    ministryTe: 'చేనేత & జౌళి శాఖ',
  },
  'Jagananna Thodu & PM SVANidhi Micro-Credit': {
    nameTe: 'చిరు వ్యాపారుల వడ్డీ లేని రుణ పథకం (PM SVANidhi)',
    descriptionTe:
      'వీధి వ్యాపారులు మరియు చిన్న హస్తకళాకారులకు రూ. 10,000 నుండి రూ. 50,000 వరకు వడ్డీ లేని వర్కింగ్ క్యాపిటల్ రుణాలు.',
    benefit: '₹10K – ₹50K Loan',
    beneficiaries: '15L+',
    ministry: 'Municipal / MEPMA',
    ministryTe: 'పట్టణ పేదరిక నిర్మూలన',
  },
  'SADAREM Differently Abled Welfare & Aids': {
    nameTe: 'సదరం దివ్యాంగుల సంక్షేమం & సహాయ పరికరాలు',
    descriptionTe:
      '40%+ వైకల్యం ఉన్నవారికి సదరం సర్టిఫికేట్, ఉచిత ట్రైసైకిళ్లు, వినికిడి యంత్రాలు మరియు నెలవారీ పెన్షన్.',
    benefit: 'Aids + ₹6K–₹15K/mo',
    beneficiaries: '7L+',
    ministry: 'Welfare of Differently Abled',
    ministryTe: 'దివ్యాంగుల సంక్షేమ శాఖ',
  },
  'PM-KISAN Samman Nidhi (Central)': {
    nameTe: 'పీఎం కిసాన్ సమ్మాన్ నిధి (కేంద్ర పథకం)',
    descriptionTe:
      'భూమి కలిగిన రైతు కుటుంబాల బ్యాంకు ఖాతాలలో మూడు విడతలుగా సంవత్సరానికి రూ. 6,000 ఆదాయ సహాయం.',
    benefit: '₹6,000 / yr',
    beneficiaries: '11 Cr+',
    ministry: 'Ministry of Agriculture',
    ministryTe: 'కేంద్ర వ్యవసాయ మంత్రిత్వ శాఖ',
  },
  'Ayushman Bharat PM-JAY': {
    nameTe: 'ఆయుష్మాన్ భారత్ (PM-JAY)',
    descriptionTe:
      'ప్రభుత్వ మరియు ప్రైవేట్ ఆసుపత్రులలో ప్రతి కుటుంబానికి సంవత్సరానికి రూ. 5 లక్షల వరకు నగదు రహిత చికిత్స.',
    benefit: '₹5 Lakh / yr',
    beneficiaries: '50 Cr+',
    ministry: 'National Health Authority',
    ministryTe: 'జాతీయ ఆరోగ్య సంస్థ',
  },
  'PM Vishwakarma Artisan & Craft Support': {
    nameTe: 'పీఎం విశ్వకర్మ హస్తకళాకారుల పథకం',
    descriptionTe:
      'సాంప్రదాయ వృత్తుల వారికి నైపుణ్య శిక్షణ, రూ. 15,000 టూల్‌కిట్ వోచర్ మరియు రూ. 3 లక్షల వరకు తక్కువ వడ్డీ రుణం.',
    benefit: '₹15K Toolkit + ₹3L Loan',
    beneficiaries: '30L+',
    ministry: 'Ministry of MSME',
    ministryTe: 'కేంద్ర MSME మంత్రిత్వ శాఖ',
  },
}

export const FALLBACK_SCHEMES_CATALOG = [
  {
    id: -1,
    is_preview: true,
    name: 'YSR Rythu Bharosa - PM Kisan',
    category: 'Agriculture',
    description:
      'Direct investment support of ₹13,500 per year to eligible farmer families for input costs, crop insurance, and welfare.',
    eligibility_criteria:
      'Small, marginal, and tenant farmer families cultivating agricultural land in Andhra Pradesh with valid land or CCRC records.',
    required_documents: ['Aadhaar Card', 'Pattadar Passbook or CCRC Card', 'Bank Passbook', 'Rice Card'],
    eligibility_rules: { min_age: 18, max_annual_income: 300000, allowed_states: ['Andhra Pradesh'] },
    application_procedure:
      'Verify land details at the Village Secretariat (Grama Sachivalayam) or Rythu Bharosa Kendra (RBK) with e-KYC.',
    source_url: 'https://ysrrythubharosa.ap.gov.in',
    verification_status: 'verified',
  },
  {
    id: -2,
    is_preview: true,
    name: 'Dr. YSR Aarogyasri Health Care Trust',
    category: 'Health',
    description:
      'Cashless secondary and tertiary medical treatment coverage up to ₹25 lakh per family per year at empanelled network hospitals.',
    eligibility_criteria: 'Families holding a valid White Rice Card with annual family income up to ₹5,00,000.',
    required_documents: ['Aarogyasri Health Card', 'White Rice Card', 'Aadhaar Card', 'Income Certificate'],
    eligibility_rules: { max_annual_income: 500000, allowed_states: ['Andhra Pradesh'] },
    application_procedure: 'Visit any empanelled hospital Aarogyasri Mithra helpdesk or Grama/Ward Sachivalayam.',
    source_url: 'https://www.ysraarogyasri.ap.gov.in',
    verification_status: 'verified',
  },
  {
    id: -3,
    is_preview: true,
    name: 'Jagananna Amma Vodi / Thalliki Vandanam',
    category: 'Education',
    description:
      'Annual financial assistance to mothers or guardians to support school education for children studying in Classes 1 to 12.',
    eligibility_criteria: 'Mothers or guardians below poverty line whose children maintain 75% school attendance.',
    required_documents: ['Mother Aadhaar Card', 'School Attendance Record', 'White Rice Card', 'Bank Passbook'],
    eligibility_rules: { min_age: 18, max_annual_income: 120000, allowed_states: ['Andhra Pradesh'], allowed_genders: ['Female'] },
    application_procedure: 'Submit student and mother details through the school headmaster and complete e-KYC.',
    source_url: 'https://jaganannaammavodi.ap.gov.in',
    verification_status: 'verified',
  },
  {
    id: -4,
    is_preview: true,
    name: 'Jagananna Vidya Deevena (RTF)',
    category: 'Education',
    description:
      'Full tuition fee reimbursement credited directly to mothers’ bank accounts for students pursuing ITI, Polytechnic, Degree, or PG courses.',
    eligibility_criteria: 'Students from families with annual income below ₹2,50,000 enrolled in post-matric courses.',
    required_documents: ['Student & Mother Aadhaar', 'Income Certificate', 'College Admission Receipt'],
    eligibility_rules: { min_age: 16, max_age: 35, max_annual_income: 250000, allowed_states: ['Andhra Pradesh'] },
    application_procedure: 'Apply on the Jnanabhumi portal through the college administration with biometric e-KYC.',
    source_url: 'https://jnanabhumi.ap.gov.in',
    verification_status: 'verified',
  },
  {
    id: -5,
    is_preview: true,
    name: 'NTR Bharosa Social Security Pension',
    category: 'Senior Citizens',
    description:
      'Monthly social security pension providing ₹4,000 for senior citizens, widows, and weavers, and ₹6,000–₹15,000 for differently abled.',
    eligibility_criteria: 'BPL families; senior citizens aged 60+, widows, or persons with 40%+ certified disability.',
    required_documents: ['Aadhaar Card', 'Age Proof / SADAREM Certificate', 'White Rice Card', 'Income Certificate'],
    eligibility_rules: { min_age: 60, max_annual_income: 120000, allowed_states: ['Andhra Pradesh'] },
    application_procedure: 'Submit pension application through the Grama/Ward Sachivalayam Digital Assistant.',
    source_url: 'https://sspensions.ap.gov.in',
    verification_status: 'verified',
  },
  {
    id: -6,
    is_preview: true,
    name: 'YSR Housing / PMAY-G Rural & Urban Housing',
    category: 'Housing',
    description:
      'Financial and site-allotment assistance for constructing permanent pucca houses for homeless and economically weaker families.',
    eligibility_criteria: 'Houseless families or families in kutcha dwellings within EWS/LIG income limits.',
    required_documents: ['Aadhaar Card', 'Rice Card', 'Income Certificate', 'House Site Patta'],
    eligibility_rules: { min_age: 18, max_annual_income: 300000, allowed_states: ['Andhra Pradesh', 'All India'] },
    application_procedure: 'Apply via Ward/Grama Sachivalayam Housing Department or the official PMAY portal.',
    source_url: 'https://pmaymis.gov.in',
    verification_status: 'verified',
  },
  {
    id: -7,
    is_preview: true,
    name: 'YSR Kapu Nestham / Women Welfare Support',
    category: 'Women & Child',
    description:
      'Annual financial assistance of ₹15,000 to eligible women aged 45 to 60 years for livelihood stability and self-employment.',
    eligibility_criteria: 'Women residents aged 45 to 60 years from eligible economically weaker households.',
    required_documents: ['Aadhaar Card', 'Community Certificate', 'White Rice Card', 'Bank Passbook'],
    eligibility_rules: { min_age: 45, max_age: 60, max_annual_income: 120000, allowed_states: ['Andhra Pradesh'], allowed_genders: ['Female'] },
    application_procedure: 'Apply at the nearest Grama or Ward Sachivalayam with supporting verification.',
    source_url: 'https://navasakam.ap.gov.in',
    verification_status: 'verified',
  },
  {
    id: -8,
    is_preview: true,
    name: 'YSR Matsyakara Bharosa',
    category: 'Fisheries',
    description: 'Annual fishing-ban relief of ₹10,000 to marine fishermen families and diesel subsidy support.',
    eligibility_criteria: 'Active marine/inland fishermen aged 21 to 60 years with Fisheries Department registration.',
    required_documents: ['Aadhaar Card', 'Fisherman Biometric ID', 'Bank Passbook', 'Rice Card'],
    eligibility_rules: { min_age: 21, max_age: 60, max_annual_income: 200000, allowed_states: ['Andhra Pradesh'] },
    application_procedure: 'Register vessel and crew records through the Village Fisheries Assistant.',
    source_url: 'https://fisheries.ap.gov.in',
    verification_status: 'verified',
  },
  {
    id: -9,
    is_preview: true,
    name: 'Deepam 2.0 Free LPG Cylinder Scheme',
    category: 'Energy',
    description: 'Up to 3 free domestic LPG cylinder refills per year credited via Direct Benefit Transfer for eligible households.',
    eligibility_criteria: 'BPL households holding an active domestic LPG connection and valid Rice Card.',
    required_documents: ['Aadhaar Card', 'Active LPG Consumer Book', 'White Rice Card', 'Bank Account'],
    eligibility_rules: { min_age: 18, max_annual_income: 200000, allowed_states: ['Andhra Pradesh'] },
    application_procedure: 'Link Aadhaar and Rice Card with your LPG distributor and complete e-KYC.',
    source_url: 'https://civilsupplies.ap.gov.in',
    verification_status: 'verified',
  },
  {
    id: -10,
    is_preview: true,
    name: 'AP Skill Development & Youth Employment',
    category: 'Labour & Jobs',
    description: 'Free industry-certified technical training, placement assistance, and stipend support for unemployed youth.',
    eligibility_criteria: 'Unemployed youth aged 18 to 35 years residing in Andhra Pradesh.',
    required_documents: ['Aadhaar Card', 'Education Certificates', 'Passport Photo', 'Bank Account'],
    eligibility_rules: { min_age: 18, max_age: 35, allowed_states: ['Andhra Pradesh'] },
    application_procedure: 'Register online at the APSSDC portal and choose a district skill hub course.',
    source_url: 'https://www.apssdc.in',
    verification_status: 'verified',
  },
  {
    id: -11,
    is_preview: true,
    name: 'YSR Nethanna Nestham (Handloom Weavers)',
    category: 'Handlooms',
    description: 'Annual financial aid of ₹24,000 per handloom weaver family owning a functional handloom.',
    eligibility_criteria: 'BPL handloom weaver families in Andhra Pradesh owning an active traditional handloom.',
    required_documents: ['Aadhaar Card', 'Handloom Verification', 'White Rice Card', 'Bank Passbook'],
    eligibility_rules: { min_age: 18, max_annual_income: 150000, allowed_states: ['Andhra Pradesh'] },
    application_procedure: 'Apply at the Grama/Ward Sachivalayam for geo-tagged loom verification.',
    source_url: 'https://handlooms.ap.gov.in',
    verification_status: 'verified',
  },
  {
    id: -12,
    is_preview: true,
    name: 'Jagananna Thodu & PM SVANidhi Micro-Credit',
    category: 'Finance & MSME',
    description: 'Interest-free working capital loans of ₹10,000 to ₹50,000 for street vendors and traditional artisans.',
    eligibility_criteria: 'Street vendors, hawkers, and micro-artisans aged 18+ with valid trade identity.',
    required_documents: ['Aadhaar Card', 'Vendor Certificate', 'Bank Passbook'],
    eligibility_rules: { min_age: 18, max_annual_income: 250000, allowed_states: ['Andhra Pradesh', 'All India'] },
    application_procedure: 'Submit vendor application via MEPMA/SERP at the Ward/Grama Sachivalayam.',
    source_url: 'https://pmsvanidhi.mohua.gov.in',
    verification_status: 'verified',
  },
  {
    id: -13,
    is_preview: true,
    name: 'SADAREM Differently Abled Welfare & Aids',
    category: 'Differently Abled',
    description: 'Disability certification, assistive devices, education scholarships, and monthly pension support.',
    eligibility_criteria: 'Residents with 40%+ permanent disability certified via SADAREM medical assessment.',
    required_documents: ['Aadhaar Card', 'SADAREM Disability Certificate', 'Rice Card'],
    eligibility_rules: { max_annual_income: 200000, allowed_states: ['Andhra Pradesh'] },
    application_procedure: 'Book a SADAREM medical camp slot at MeeSeva or Sachivalayam.',
    source_url: 'https://sadarem.ap.gov.in',
    verification_status: 'verified',
  },
  {
    id: -14,
    is_preview: true,
    name: 'PM-KISAN Samman Nidhi (Central)',
    category: 'Agriculture',
    description: 'Central income support of ₹6,000 per year in three installments directly into farmer bank accounts.',
    eligibility_criteria: 'Landholding farmer families across India subject to exclusion criteria.',
    required_documents: ['Aadhaar Card', 'Landholding Record', 'Aadhaar-seeded Bank Account'],
    eligibility_rules: { min_age: 18, allowed_states: ['Andhra Pradesh', 'All India'] },
    application_procedure: 'Register on pmkisan.gov.in or via agriculture officer / CSC center.',
    source_url: 'https://pmkisan.gov.in',
    verification_status: 'verified',
  },
  {
    id: -15,
    is_preview: true,
    name: 'Ayushman Bharat PM-JAY',
    category: 'Health',
    description: 'National health assurance offering ₹5 lakh per family per year for cashless hospitalization.',
    eligibility_criteria: 'Economically vulnerable families or seniors aged 70+.',
    required_documents: ['Aadhaar Card', 'Ration Card / Family ID'],
    eligibility_rules: { max_annual_income: 300000, allowed_states: ['Andhra Pradesh', 'All India'] },
    application_procedure: 'Verify eligibility on beneficiary.nha.gov.in and generate Ayushman card.',
    source_url: 'https://pmjay.gov.in',
    verification_status: 'verified',
  },
  {
    id: -16,
    is_preview: true,
    name: 'PM Vishwakarma Artisan & Craft Support',
    category: 'Finance & MSME',
    description: 'Skill upgradation, ₹15,000 toolkit voucher, and concessional credit up to ₹3 lakh for artisans.',
    eligibility_criteria: 'Artisans and craftspeople aged 18+ engaged in recognized traditional trades.',
    required_documents: ['Aadhaar Card', 'Bank Account Details', 'Ration Card'],
    eligibility_rules: { min_age: 18, allowed_states: ['Andhra Pradesh', 'All India'] },
    application_procedure: 'Apply at the nearest CSC center with Aadhaar biometric authentication.',
    source_url: 'https://pmvishwakarma.gov.in',
    verification_status: 'verified',
  },
]

export const NOTICE_UPDATES = [
  {
    id: 'n1',
    dot: 'orange',
    titleEn: 'YSR Kapu Nestham — New registrations & e-KYC open for eligible families',
    titleTe: 'మహిళా సంక్షేమం — అర్హులైన కుటుంబాలకు కొత్త నమోదు మరియు e-KYC ప్రారంభం',
    dateEn: '15 MAR 2026',
    dateTe: '15 మార్చి 2026',
    isNew: true,
    category: 'Women & Child',
  },
  {
    id: 'n2',
    dot: 'blue',
    titleEn: 'PM SVANidhi & Thodu — Working capital loan applications open for street vendors',
    titleTe: 'చిరు వ్యాపారుల రుణ పథకం — కొత్త వర్కింగ్ క్యాపిటల్ దరఖాస్తులు ప్రారంభం',
    dateEn: '10 MAR 2026',
    dateTe: '10 మార్చి 2026',
    isNew: false,
    category: 'Finance & MSME',
  },
  {
    id: 'n3',
    dot: 'green',
    titleEn: 'AP Skill Development — New technical training batches open across 26 districts',
    titleTe: 'AP నైపుణ్యాభివృద్ధి — 26 జిల్లాలలో కొత్త సాంకేతిక శిక్షణ బ్యాచ్‌లు ప్రారంభం',
    dateEn: '08 MAR 2026',
    dateTe: '08 మార్చి 2026',
    isNew: false,
    category: 'Labour & Jobs',
  },
  {
    id: 'n4',
    dot: 'orange',
    titleEn: 'Deepam 2.0 & Amma Vodi — Verify Aadhaar-Rice Card e-KYC at Sachivalayam',
    titleTe: 'దీపం 2.0 & అమ్మ ఒడి — సచివాలయంలో ఆధార్-రైస్ కార్డు e-KYC పూర్తి చేయండి',
    dateEn: '06 MAR 2026',
    dateTe: '06 మార్చి 2026',
    isNew: true,
    category: 'Energy',
  },
]

export function getSchemeLocalized(scheme, lang) {
  const meta = SCHEME_BILINGUAL_META[scheme.name] || {}
  const catMeta = SCHEME_CATEGORIES.find(
    c => c.id.toLowerCase() === String(scheme.category || '').toLowerCase(),
  )
  return {
    title: lang === 'te' && meta.nameTe ? meta.nameTe : scheme.name,
    secondaryTitle: lang === 'te' ? scheme.name : meta.nameTe || '',
    description: lang === 'te' && meta.descriptionTe ? meta.descriptionTe : scheme.description,
    categoryLabel:
      lang === 'te'
        ? catMeta?.labelTe || scheme.category
        : scheme.category,
    benefit: meta.benefit || null,
    beneficiaries: meta.beneficiaries || null,
    ministry: lang === 'te' ? meta.ministryTe || meta.ministry : meta.ministry,
  }
}

export function evaluateLocalEligibility(scheme, profile) {
  const rules = scheme.eligibility_rules || {}
  const age = Number(profile.age)
  const income = Number(profile.annual_income)
  const state = (profile.state || '').trim().toLowerCase()
  const gender = (profile.gender || '').trim().toLowerCase()

  const checks = []
  if (rules.min_age !== undefined && !Number.isNaN(age)) {
    checks.push(age >= Number(rules.min_age))
  }
  if (rules.max_age !== undefined && !Number.isNaN(age)) {
    checks.push(age <= Number(rules.max_age))
  }
  if (rules.max_annual_income !== undefined && !Number.isNaN(income)) {
    checks.push(income <= Number(rules.max_annual_income))
  }
  if (Array.isArray(rules.allowed_states) && state) {
    const allowed = rules.allowed_states.map(s => String(s).toLowerCase())
    if (!allowed.includes('all india')) {
      checks.push(allowed.includes(state))
    }
  }
  if (Array.isArray(rules.allowed_genders) && gender) {
    const allowed = rules.allowed_genders.map(g => String(g).toLowerCase())
    checks.push(allowed.includes(gender))
  }
  if (checks.length === 0) return 'review'
  return checks.every(Boolean) ? 'match' : 'no_match'
}
