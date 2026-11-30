(function () {
  var labels = {
    copter_type: "造型结构",
    weight_sign: "重量类型",
    total_weight: "负载重量",
    hover_time: "悬停时间",
    altitude: "飞行海拔",
    aero_shape: "气动外形",
    design_purpose: "设计用途",
    battery_type: "电池类型",
    data_source: "选择搜索数据库"
  };

  var purposeNames = [
    "悬停飞行",
    "最大载重",
    "机动特技",
    "航拍摄影",
    "高速前飞",
    "植保植保",
    "货运运输",
    "行业巡检",
    "勘探侦查"
  ];

  var copterNames = {
    "3:1": "三旋翼",
    "4:1": "四旋翼",
    "6:1": "六旋翼",
    "8:1": "八旋翼",
    "3:2": "Y6 共轴六桨",
    "4:2": "X8 共轴八桨"
  };

  var weightSignNames = {
    0: "整机重量",
    1: "负载重量",
    2: "机架+负载"
  };

  var weightValueLabels = {
    0: "整机重量",
    1: "负载重量",
    2: "机架+负载重量"
  };

  var dataSourceNames = {
    0: "完整实测数据库",
    9: "全部数据库"
  };

  var batteryTypeNames = {
    lipo: "普通 LiPo",
    lihv: "LiHV",
    liion: "Li-ion（三元锂）",
    lfp: "LFP"
  };

  var aeroShapeNames = {
    "0": "非常好",
    "1": "好",
    "2": "一般",
    "3": "差",
    "4": "很差",
    custom: "自定义"
  };

  var missionProfiles = {
    0: { copter_type: "4:1", weight_sign: 0, total_weight: 2.0, hover_time: 35, altitude: 50 },
    1: { copter_type: "6:1", weight_sign: 1, total_weight: 3.0, hover_time: 15, altitude: 50 },
    2: { copter_type: "4:1", weight_sign: 0, total_weight: 1.2, hover_time: 8, altitude: 50 },
    3: { copter_type: "4:1", weight_sign: 0, total_weight: 2.0, hover_time: 25, altitude: 100 },
    4: { copter_type: "4:1", weight_sign: 0, total_weight: 1.8, hover_time: 12, altitude: 50 },
    5: { copter_type: "6:1", weight_sign: 1, total_weight: 10.0, hover_time: 15, altitude: 20 },
    6: { copter_type: "6:1", weight_sign: 1, total_weight: 2.0, hover_time: 25, altitude: 80 },
    7: { copter_type: "6:1", weight_sign: 0, total_weight: 4.0, hover_time: 30, altitude: 100 },
    8: { copter_type: "6:1", weight_sign: 0, total_weight: 3.5, hover_time: 35, altitude: 300 }
  };

  var zhLabels = labels;
  var zhPurposeNames = purposeNames;
  var zhCopterNames = copterNames;
  var zhWeightSignNames = weightSignNames;
  var zhWeightValueLabels = weightValueLabels;
  var zhDataSourceNames = dataSourceNames;
  var zhBatteryTypeNames = batteryTypeNames;
  var zhAeroShapeNames = aeroShapeNames;

  var enLabels = {
    copter_type: "Airframe",
    weight_sign: "Weight Type",
    total_weight: "Payload Weight",
    hover_time: "Hover Time",
    altitude: "Flight Altitude",
    aero_shape: "Aerodynamic Shape",
    design_purpose: "Design Purpose",
    battery_type: "Battery Type",
    data_source: "Search Database"
  };
  var enPurposeNames = [
    "Hover",
    "Max Payload",
    "Acrobatics",
    "Aerial Photography",
    "High-speed Forward Flight",
    "Plant Protection",
    "Cargo Transport",
    "Industrial Inspection",
    "Exploration/Reconnaissance"
  ];
  var enCopterNames = {
    "3:1": "Trirotor",
    "4:1": "Quadrotor",
    "6:1": "Hexacopter",
    "8:1": "Octocopter",
    "3:2": "Y6 coaxial hexacopter",
    "4:2": "X8 coaxial octocopter"
  };
  var enWeightSignNames = {
    0: "All-up Weight",
    1: "Payload Weight",
    2: "Frame + Payload"
  };
  var enWeightValueLabels = {
    0: "All-up Weight",
    1: "Payload Weight",
    2: "Frame + Payload Weight"
  };
  var enDataSourceNames = {
    0: "Complete Measured DB",
    9: "All Databases"
  };
  var enBatteryTypeNames = {
    lipo: "Standard LiPo",
    lihv: "LiHV",
    liion: "Li-ion NMC",
    lfp: "LFP"
  };
  var enAeroShapeNames = {
    "0": "Excellent",
    "1": "Good",
    "2": "Medium",
    "3": "Poor",
    "4": "Very Poor",
    custom: "Custom"
  };

  var assistantText = {
    zh: {
      unlimited: "不限制",
      off: "不参与",
      low: "低",
      medium: "中",
      high: "高",
      priority: "优先",
      prefEndurance: "续航",
      prefPayload: "负载",
      prefAgility: "灵活度",
      prefSafety: "安全余量",
      prefLightweight: "机身重量尺寸",
      prefCostEffectiveness: "性价比",
      aiCompletionTitle: "AI 已根据现有描述补齐一版可执行参数，请你确认。",
      localCompletionTitle: "AI 服务暂时不可用，我先按保守规则补齐一版可执行参数，请你确认。",
      completionNotePrefix: "补齐依据：",
      confirmYes: "是，按这个选型",
      confirmNo: "不是，我补充",
      paramsFilled: "参数已填入统一 V2 页面。",
      statusApplySmart: "已填入参数并应用智能建议权重，正在调用 Selection V2 新数据选型。",
      statusApplyNormal: "已填入参数，正在调用当前页面选型。",
      statusNoRecalc: "没有找到原页面 ReCalc() 函数。",
      calcDoneMessage: "计算完毕，请查看下方推荐结果。你也可以继续调整需求。",
      calcDoneStatus: "计算完毕，请查看推荐结果。",
      feedbackAlready: "这次结果的反馈已经记录。重新计算后可以再次反馈。",
      feedbackSaving: "正在记录反馈...",
      feedbackSaved: "反馈已记录，谢谢。",
      feedbackSavedMessage: "已记录反馈。后续这些反馈会先进入统计分析，用来改进 AI/任务推荐倾向。",
      feedbackFailed: "反馈记录失败。",
      noResultExplain: "当前表格还没有结果。可以先发送需求同步参数，再使用页面原来的逆向求解按钮。",
      explainCountPrefix: "当前共有 ",
      explainCountSuffix: " 条结果。",
      explainTop: "首选方案：",
      explainMotor: "电机",
      explainEsc: "电调",
      explainProp: "螺旋桨",
      explainBattery: "电池",
      explainFrame: "机架",
      explainHover: "悬停",
      explainPayloadMargin: "载荷余量",
      explainFlightSpeed: "最大前飞速度",
      explainSource: "当前结果来自统一 V2 页面。",
      explainDirections: "优化方向：",
      explainSafety: "若任务更看重安全：提高安全余量或选择更保守的悬停时间。",
      explainEndurance: "若任务更看重续航：提高续航时间权重，并关注电池容量和整机重量。",
      explainPayload: "若任务更看重载荷：提高载荷能力权重，并复核电机/桨/电池余量。",
      explainSpeed: "若任务更看重速度：选择“高速前飞”或“机动特技”用途，并结合气动外形复核最大前飞速度。",
      explainFew: "若结果数量少：放宽载重、悬停时间或数据库范围后重新计算。",
      fetchUnsupported: "当前浏览器不支持 fetch",
      aiStatusPrefix: "AI 服务返回 ",
      aiNoParams: "AI 解析没有返回参数",
      aiTimeout: "AI 服务超时",
      aiRateLimitTitle: "AI 请求次数已达上限",
      aiRateLimitMessage: "当前 IP 最近 {windowHours} 小时已达到 {limit} 次 AI 请求上限。DeepSeek 已暂停调用，本次仅使用本地规则生成参数。请在 {duration} 后重试（预计 {time} 恢复）。",
      aiRateLimitHour: "小时",
      aiRateLimitMinute: "分钟",
      aiRateLimitLessMinute: "不到 1 分钟",
      aiIpBlockedTitle: "当前 IP 已被禁用",
      aiIpBlocked: "当前 IP 已被管理员永久禁用。DeepSeek 不会被调用，请联系网站管理员。",
      aiIpBlockedUntil: "当前 IP 已被临时禁用。DeepSeek 不会被调用，预计在 {time} 后恢复。",
      clarifyMessage: "好的，我先不计算。你可以只补充你知道的部分，例如用途、载重、续航/悬停、海拔或偏好；我会再结合上下文补齐一版方案让你确认。",
      clarifyStatus: "等待补充后重新生成候选方案。",
      supplementPrefix: "补充信息：",
      completionLoading: "正在根据现有信息补齐候选方案...",
      confirmAiStatus: "请确认 AI 补齐的参数是否可以用于选型。",
      confirmLocalStatus: "请确认补齐的参数是否可以用于选型。",
      optionsTitle: "AI 已完成三种目标的动力选型。",
      optionBalanced: "综合考虑",
      optionBalancedDesc: "按任务需求平衡各项推荐倾向。",
      optionEndurance: "最长续航",
      optionEnduranceDesc: "优先寻找悬停时间更长的组合。",
      optionCapacity: "性价比（最低整机估价）",
      optionCapacityDesc: "满足任务约束后，选择整机估算价最低的方案；可与其他方案相同。",
      optionChoose: "选择并开始选型",
      optionsStatus: "三种方案已生成，可直接评估或转到自助选型继续调整。",
      optionSelected: "已选择参数方案，正在调用 Selection V2 计算动力配置。",
      needInput: "先描述你的需求，例如：载重2kg，续航20分钟，外卖配送。",
      understanding: "正在理解需求...",
      comparisonLoading: "正在计算综合、最长续航和最高性价比三种方案...",
      comparisonDone: "三种方案已完成，可直接查看完整参数或进入飞行评估。",
      localRuleMessage: "AI 服务响应较慢，已用后端本地规则解析。请核对参数后确认选型。",
      aiMissingKeyMessage: "AI 接口未配置 API Key，已用后端本地规则解析。请核对参数后确认选型。",
      aiServiceFailedMessage: "AI 接口暂时不可用，已用后端本地规则解析。请核对参数后确认选型。",
      aiParsedMessage: "AI 已解析任务，请核对下方参数。可先修改，再点击“确认并选型”。",
      parseFallbackPrefix: "AI 解析暂时不可用，已改用本地规则解析并同步到页面。\n原因：",
      toggle: "AI 选型",
      panelTitle: "AI 选型助手",
      collapse: "收起",
      paramsTitle: "任务理解卡片",
      prefTitle: "当前推荐倾向",
      inputPlaceholder: "例如：我要一架外卖配送无人机，载重2kg，续航20分钟，海拔100米。\n也可以只说：续航时间长一些，整机轻一些。",
      resetChat: "清空对话",
      history: "选型记录",
      historyTitle: "选型记录",
      historyEmpty: "还没有选型记录。完成一次 AI 选型后，三套方案会自动保存在这里。",
      historyView: "查看方案",
      historyDelete: "删除记录",
      historyDeleteConfirm: "确定删除这条选型记录吗？",
      historyScenario: "场景描述",
      resultsTitle: "推荐结果",
      resultsWaiting: "等待生成方案",
      resultsAwaitingConfirmation: "等待参数确认",
      resultsReady: "已生成 {count} 个方案",
      contributePrice: "补充价格",
      contributionTitle: "补充电机价格",
      contributionMotor: "电机型号",
      contributionUnitPrice: "单个电机价格",
      contributionCurrency: "币种",
      contributionSource: "价格来源链接",
      contributionSourcePlaceholder: "粘贴官网、商城或商品页面地址",
      contributionNote: "补充说明",
      contributionNotePlaceholder: "可填写含税、促销、地区或核验日期",
      contributionCancel: "取消",
      contributionSubmit: "保存价格",
      contributionSaving: "正在提交价格...",
      contributionSuccess: "价格已保存。",
      contributionFailed: "价格提交失败，请稍后重试。",
      contributionMotorUnavailable: "该电机型号未在选型数据库中找到，请重新生成方案后再试。",
      contributionServiceError: "价格服务或数据库暂时不可用，请稍后重试。",
      contributionInvalidPrice: "请输入有效的单个电机价格。",
      contributionInvalidUrl: "请输入以 http:// 或 https:// 开头的来源链接。",
      contributionSaved: "用户补充 · 已保存",
      send: "发送消息",
      feedbackTitle: "这组推荐有用吗？",
      useful: "有用",
      notSuitable: "不合适",
      tagEndurance: "想要更长续航",
      tagPayload: "想要更大载重",
      tagSafety: "想要更保守",
      tagSpeed: "想要更快",
      tagLightweight: "想要更轻",
      tagTop1: "首选不合理",
      tagFew: "结果太少",
      feedbackPlaceholder: "可以补充说明哪里不合适，例如首选方案太重、续航不够、余量太低等。",
      feedbackSubmit: "提交文字反馈",
      feedbackDone: "已记录反馈。重新计算后可以再次反馈。",
      welcome: "请描述无人机的使用场景、载重、续航、海拔或预算。AI 会先解析任务参数，您可修改并确认，再生成综合考虑、最长续航和最高性价比三种完整动力方案。",
      noPendingPlan: "当前没有待确认的补全方案。",
      confirmYesUser: "是，按这个选型",
      confirmNoUser: "不是，我补充",
      confirmStart: "好的，我会按这版补齐参数同步页面并开始选型。",
      resetDone: "已清空。可以重新描述需求。",
      feedbackNeedReason: "请选择原因，也可以补充文字说明。",
      feedbackNeedText: "请先输入一段不合适的说明，或选择上面的原因按钮。",
      assumeFrame: "造型结构沿用当前页面：",
      assumePurpose: "用途暂按当前页面：",
      assumePayload: "载荷按保守默认：",
      assumeHover: "悬停/续航按任务默认：",
      assumeAltitude: "飞行海拔沿用当前页面：",
      assumeFrameProfile: "造型结构按典型任务画像：",
      assumePurposeProfile: "用途按任务场景判断：",
      assumeWeightProfile: "重量按典型任务画像：",
      assumeHoverProfile: "悬停/续航按典型任务画像：",
      assumeAltitudeProfile: "飞行海拔按典型任务画像：",
      assumeAiModel: "DeepSeek 已根据任务语义补齐未明确字段；页面选型需要单值输入，因此卡片展示的是 AI 给出的一组代表性可执行参数。",
      assumeAiWeightRange: "DeepSeek 估计重量合理范围：{range} kg，当前采用代表值 {value} kg。",
      assumeData: "选择搜索数据库沿用当前选择：",
      assumeAero: "气动外形沿用当前页面："
    },
    en: {
      unlimited: "Unlimited",
      off: "Off",
      low: "Low",
      medium: "Medium",
      high: "High",
      priority: "Priority",
      prefEndurance: "Endurance",
      prefPayload: "Payload",
      prefAgility: "Agility",
      prefSafety: "Safety Margin",
      prefLightweight: "Aircraft Weight and Size",
      prefCostEffectiveness: "Value",
      aiCompletionTitle: "AI has completed an executable parameter set from your description. Please confirm.",
      localCompletionTitle: "AI service is temporarily unavailable, so I completed a conservative parameter set for confirmation.",
      completionNotePrefix: "Completion basis: ",
      confirmYes: "Yes, use this setup",
      confirmNo: "No, I will add details",
      paramsFilled: "Parameters have been filled into the unified V2 page.",
      statusApplySmart: "Parameters filled and smart preference weights applied. Running Selection V2 with the new database.",
      statusApplyNormal: "Parameters filled. Running the current page selection.",
      statusNoRecalc: "Original ReCalc() function was not found.",
      calcDoneMessage: "Calculation completed. Please check the recommendation results below. You can continue refining the requirements.",
      calcDoneStatus: "Calculation completed. Please check the recommendation results.",
      feedbackAlready: "Feedback for this result has already been recorded. Recalculate to submit another feedback item.",
      feedbackSaving: "Saving feedback...",
      feedbackSaved: "Feedback recorded. Thank you.",
      feedbackSavedMessage: "Feedback recorded. These notes will be aggregated later to improve AI/task recommendation preferences.",
      feedbackFailed: "Failed to record feedback.",
      noResultExplain: "There are no table results yet. Send requirements to sync parameters, then use the original reverse-design button.",
      explainCountPrefix: "There are ",
      explainCountSuffix: " result(s).",
      explainTop: "Top recommendation:",
      explainMotor: "Motor",
      explainEsc: "ESC",
      explainProp: "Propeller",
      explainBattery: "Battery",
      explainFrame: "Frame",
      explainHover: "Hover",
      explainPayloadMargin: "Payload margin",
      explainFlightSpeed: "Maximum forward speed",
      explainSource: "The current result comes from the unified V2 page.",
      explainDirections: "Optimization directions:",
      explainSafety: "If safety matters more: increase the safety-margin preference or choose a more conservative hover-time target.",
      explainEndurance: "If endurance matters more: increase the endurance preference and watch battery capacity and all-up weight.",
      explainPayload: "If payload matters more: increase the payload preference and review motor/prop/battery margins.",
      explainSpeed: "If speed matters more, select High-speed Forward Flight or Acrobatics and review maximum forward speed together with aerodynamic shape.",
      explainFew: "If there are too few results, relax payload, hover time, or database range and calculate again.",
      fetchUnsupported: "This browser does not support fetch",
      aiStatusPrefix: "AI service returned ",
      aiNoParams: "AI parsing returned no parameters",
      aiTimeout: "AI service timed out",
      aiRateLimitTitle: "AI request limit reached",
      aiRateLimitMessage: "This IP has reached the limit of {limit} AI requests in {windowHours} hours. DeepSeek calls are paused and this result uses local rules only. Try again in {duration} (estimated recovery: {time}).",
      aiRateLimitHour: "h",
      aiRateLimitMinute: "min",
      aiRateLimitLessMinute: "less than 1 min",
      aiIpBlockedTitle: "This IP is blocked",
      aiIpBlocked: "This IP has been permanently blocked by an administrator. DeepSeek will not be called. Contact the site administrator.",
      aiIpBlockedUntil: "This IP has been temporarily blocked. DeepSeek will not be called. Estimated recovery: {time}.",
      clarifyMessage: "Okay, I will not calculate yet. Add only what you know, such as purpose, payload, endurance/hover time, altitude, or preferences. I will complete a candidate setup for confirmation.",
      clarifyStatus: "Waiting for more details before generating a candidate setup.",
      supplementPrefix: "Additional information: ",
      completionLoading: "Completing a candidate setup from the available information...",
      confirmAiStatus: "Please confirm whether the AI-completed parameters can be used for selection.",
      confirmLocalStatus: "Please confirm whether the completed parameters can be used for selection.",
      optionsTitle: "AI completed propulsion selection for three objectives.",
      optionBalanced: "Balanced",
      optionBalancedDesc: "Balances the selection criteria for the mission.",
      optionEndurance: "Maximum endurance",
      optionEnduranceDesc: "Prioritizes configurations with longer estimated hover time.",
      optionCapacity: "Best value (lowest aircraft estimate)",
      optionCapacityDesc: "Lowest estimated aircraft price among designs meeting the mission. May match another solution.",
      optionChoose: "Choose and calculate",
      optionsStatus: "Three solutions are ready for evaluation or further manual adjustment.",
      optionSelected: "Parameter profile selected. Running Selection V2 for propulsion configurations.",
      needInput: "Describe your requirement first, for example: 2 kg payload, 20 min endurance, delivery drone.",
      understanding: "Understanding requirements...",
      comparisonLoading: "Calculating balanced, maximum-endurance, and best-value solutions...",
      comparisonDone: "Three solutions are ready. Review full parameters or open flight evaluation.",
      localRuleMessage: "AI service is slow, so local backend rules were used. Review and confirm the parameters to select solutions.",
      aiMissingKeyMessage: "The AI API key is not configured, so local backend rules were used. Review and confirm the parameters to select solutions.",
      aiServiceFailedMessage: "The AI API is temporarily unavailable, so local backend rules were used. Review and confirm the parameters to select solutions.",
      aiParsedMessage: "AI parsed the mission. Review or edit the parameters below, then confirm to calculate the three solutions.",
      parseFallbackPrefix: "AI parsing is temporarily unavailable. Local rules were used and synced to the page.\nReason: ",
      toggle: "AI Selection",
      panelTitle: "AI Selection Assistant",
      collapse: "Collapse",
      paramsTitle: "Task Understanding",
      prefTitle: "Current Preferences",
      inputPlaceholder: "Example: I need a delivery drone, 2 kg payload, 20 min endurance, altitude 100 m.\nYou can also say: longer endurance and lighter all-up weight.",
      resetChat: "Clear Chat",
      history: "Selection history",
      historyTitle: "Selection history",
      historyEmpty: "No selection records yet. Three solutions will be saved here after each AI selection.",
      historyView: "View solutions",
      historyDelete: "Delete record",
      historyDeleteConfirm: "Delete this selection record?",
      historyScenario: "Scenario",
      resultsTitle: "Recommendation results",
      resultsWaiting: "Waiting for solutions",
      resultsAwaitingConfirmation: "Awaiting confirmation",
      resultsReady: "{count} solutions generated",
      contributePrice: "Add price",
      contributionTitle: "Add motor price",
      contributionMotor: "Motor",
      contributionUnitPrice: "Unit motor price",
      contributionCurrency: "Currency",
      contributionSource: "Price source URL",
      contributionSourcePlaceholder: "Paste an official store or product page URL",
      contributionNote: "Notes",
      contributionNotePlaceholder: "Optional tax, promotion, region, or checked date",
      contributionCancel: "Cancel",
      contributionSubmit: "Save price",
      contributionSaving: "Submitting price...",
      contributionSuccess: "Price saved.",
      contributionFailed: "Price submission failed. Please try again.",
      contributionMotorUnavailable: "This motor is not in the selection database. Generate the solutions again and retry.",
      contributionServiceError: "The price service or database is unavailable. Please try again later.",
      contributionInvalidPrice: "Enter a valid unit motor price.",
      contributionInvalidUrl: "Enter a source URL beginning with http:// or https://.",
      contributionSaved: "User supplied · saved",
      send: "Send Message",
      feedbackTitle: "Is this recommendation useful?",
      useful: "Useful",
      notSuitable: "Not suitable",
      tagEndurance: "Need longer endurance",
      tagPayload: "Need more payload",
      tagSafety: "Need more conservative margins",
      tagSpeed: "Need higher speed",
      tagLightweight: "Need lighter weight",
      tagTop1: "Top choice is unreasonable",
      tagFew: "Too few results",
      feedbackPlaceholder: "Add why it is unsuitable, for example: top choice is too heavy, endurance is insufficient, or margin is too low.",
      feedbackSubmit: "Submit Text Feedback",
      feedbackDone: "Feedback recorded. Recalculate to submit feedback again.",
      welcome: "Describe the mission, payload, endurance, altitude, or budget. Review, edit and confirm AI's mission parameters to generate balanced, maximum-endurance and best-value propulsion solutions.",
      noPendingPlan: "There is no completed setup waiting for confirmation.",
      confirmYesUser: "Yes, use this setup",
      confirmNoUser: "No, I will add details",
      confirmStart: "Okay, I will sync this completed parameter set and start selection.",
      resetDone: "Cleared. You can describe a new requirement.",
      feedbackNeedReason: "Select a reason or add text details.",
      feedbackNeedText: "Please enter an explanation or select one of the reason buttons above.",
      assumeFrame: "Airframe follows the current page: ",
      assumePurpose: "Purpose follows the current page: ",
      assumePayload: "Payload uses a conservative default: ",
      assumeHover: "Hover/endurance uses a mission default: ",
      assumeAltitude: "Flight altitude follows the current page: ",
      assumeFrameProfile: "Airframe uses a typical mission profile: ",
      assumePurposeProfile: "Purpose is inferred from the mission scenario: ",
      assumeWeightProfile: "Weight uses a typical mission profile: ",
      assumeHoverProfile: "Hover/endurance uses a typical mission profile: ",
      assumeAltitudeProfile: "Flight altitude uses a typical mission profile: ",
      assumeAiModel: "DeepSeek completed the unspecified fields from the task semantics. The selection page needs single-value inputs, so the card shows one representative executable parameter set from the AI.",
      assumeAiWeightRange: "DeepSeek estimated a reasonable weight range of {range} kg and uses {value} kg as the representative input.",
      assumeData: "Search database follows the current selection: ",
      assumeAero: "Aerodynamic shape follows the current page: "
    }
  };

  function currentLang() {
    return window.langDict && window.langDict.preLang === "en" ? "en" : "zh";
  }

  function uiTextValue(key) {
    var lang = currentLang();
    return assistantText[lang][key] || assistantText.zh[key] || key;
  }

  function refreshLanguageData() {
    if (currentLang() === "en") {
      labels = enLabels;
      purposeNames = enPurposeNames;
      copterNames = enCopterNames;
      weightSignNames = enWeightSignNames;
      weightValueLabels = enWeightValueLabels;
      dataSourceNames = enDataSourceNames;
      batteryTypeNames = enBatteryTypeNames;
      aeroShapeNames = enAeroShapeNames;
    } else {
      labels = zhLabels;
      purposeNames = zhPurposeNames;
      copterNames = zhCopterNames;
      weightSignNames = zhWeightSignNames;
      weightValueLabels = zhWeightValueLabels;
      dataSourceNames = zhDataSourceNames;
      batteryTypeNames = zhBatteryTypeNames;
      aeroShapeNames = zhAeroShapeNames;
    }
  }

  function preferenceDefs() {
    return [
      { key: "cost_effectiveness", label: uiTextValue("prefCostEffectiveness") },
      { key: "lightweight", label: uiTextValue("prefLightweight") },
      { key: "agility", label: uiTextValue("prefAgility") },
      { key: "endurance", label: uiTextValue("prefEndurance") },
      { key: "payload", label: uiTextValue("prefPayload") },
      { key: "safety", label: uiTextValue("prefSafety") }
    ];
  }

  refreshLanguageData();

  var state = {
    params: null,
    isParsing: false,
    parsedOnce: false,
    sessionId: null,
    lastRequestId: null,
    feedbackSubmitted: false,
    pendingClarificationText: "",
    requireConfirmationFlow: false,
    pendingCompletionParams: null,
    pendingCompletionAssumptions: [],
    pendingCompletionText: "",
    pendingCompletionSource: "local",
    pendingOptions: [],
    solutionProfiles: [],
    solutionItems: [],
    activePrompt: ""
  };

  var assistantPositionKey = "selection_v2_assistant_position";
  var selectionHistoryKey = "selection_v2_history_v1";
  var selectionHistoryLimit = 20;
  var assistantDrag = {
    active: false,
    startX: 0,
    startY: 0,
    startLeft: 0,
    startTop: 0
  };

  function ready(fn) {
    if (window.jQuery) {
      jQuery(fn);
      return;
    }
    if (document.readyState !== "loading") {
      fn();
    } else {
      document.addEventListener("DOMContentLoaded", fn);
    }
  }

  function numberOrDefault(value, fallback) {
    var parsed = parseFloat(value);
    return isNaN(parsed) ? fallback : parsed;
  }

  function intOrDefault(value, fallback) {
    var parsed = parseInt(value, 10);
    return isNaN(parsed) ? fallback : parsed;
  }

  function clampNumber(value, fallback, min, max) {
    var n = numberOrDefault(value, fallback);
    if (n < min) {
      return min;
    }
    if (n > max) {
      return max;
    }
    return n;
  }

  function getSessionId() {
    if (state.sessionId) {
      return state.sessionId;
    }
    var key = "selection_v21_session_id";
    var id = "";
    try {
      id = window.localStorage ? window.localStorage.getItem(key) : "";
      if (!id) {
        id = "v21-" + (new Date().getTime()) + "-" + Math.floor(Math.random() * 1000000);
        if (window.localStorage) {
          window.localStorage.setItem(key, id);
        }
      }
    } catch (e) {
      id = "v21-" + (new Date().getTime()) + "-" + Math.floor(Math.random() * 1000000);
    }
    state.sessionId = id;
    return id;
  }

  function newRequestId() {
    state.lastRequestId = "req-" + (new Date().getTime()) + "-" + Math.floor(Math.random() * 1000000);
    return state.lastRequestId;
  }

  function resetFeedbackState() {
    state.feedbackSubmitted = false;
    if (state.feedbackHideTimer) {
      window.clearTimeout(state.feedbackHideTimer);
      state.feedbackHideTimer = null;
    }
    jQuery(".uav-assistant-root").removeClass("is-feedback-expanded");
    jQuery(".uav-assistant-feedback").removeClass("is-submitted");
    jQuery(".uav-assistant-feedback-button,.uav-assistant-feedback-tag,.uav-assistant-feedback-submit").prop("disabled", false);
    jQuery(".uav-assistant-feedback-note").prop("disabled", false);
    jQuery(".uav-assistant-feedback-reasons").removeClass("is-open");
    jQuery(".uav-assistant-feedback-note,.uav-assistant-feedback-submit").removeClass("is-open");
    jQuery(".uav-assistant-feedback-note").val("");
    jQuery(".uav-assistant-feedback-done").hide();
  }

  function hideFeedbackLater(delayMs) {
    if (state.feedbackHideTimer) {
      window.clearTimeout(state.feedbackHideTimer);
    }
    state.feedbackHideTimer = window.setTimeout(function () {
      jQuery(".uav-assistant-root").removeClass("is-feedback-expanded");
      jQuery(".uav-assistant-feedback").stop(true, true).slideUp(160);
      state.feedbackHideTimer = null;
    }, delayMs || 3500);
  }

  function lockFeedbackState() {
    state.feedbackSubmitted = true;
    jQuery(".uav-assistant-root").removeClass("is-feedback-expanded");
    jQuery(".uav-assistant-feedback").addClass("is-submitted");
    jQuery(".uav-assistant-feedback-button,.uav-assistant-feedback-tag,.uav-assistant-feedback-submit").prop("disabled", true);
    jQuery(".uav-assistant-feedback-note").prop("disabled", true);
    jQuery(".uav-assistant-feedback-reasons").removeClass("is-open");
    jQuery(".uav-assistant-feedback-note,.uav-assistant-feedback-submit").removeClass("is-open");
    jQuery(".uav-assistant-feedback-done").show();
    hideFeedbackLater(3600);
  }

  function getQueryValue(name) {
    var query = window.location.search || "";
    if (query.charAt(0) === "?") {
      query = query.substring(1);
    }
    var parts = query.split("&");
    for (var i = 0; i < parts.length; i++) {
      if (!parts[i]) {
        continue;
      }
      var pair = parts[i].split("=");
      var key = decodeURIComponent(pair[0]);
      if (key === name) {
        return pair.length > 1 ? decodeURIComponent(pair.slice(1).join("=")) : "";
      }
    }
    return null;
  }

  function isUnifiedV2Mode() {
    if (window.forceSelectionV2Mode === true || window.forceSelectionV2Mode === "true" || window.forceSelectionV2Mode === 1) {
      return true;
    }
    if (typeof window.isSelectionV2Mode === "function") {
      return window.isSelectionV2Mode();
    }
    var algo = getQueryValue("algo");
    return algo !== null && String(algo).toLowerCase() === "v2";
  }

  function normalizeBatteryTypeKey(value) {
    var idMap = { "0": "lipo", "1": "lihv", "2": "liion", "3": "lfp" };
    var raw = String(value === null || typeof value === "undefined" ? "" : value).toLowerCase();
    if (idMap[raw]) {
      return idMap[raw];
    }
    var key = raw.replace(/[^a-z0-9]/g, "");
    if (key === "lihv" || key === "highvoltagelipo") {
      return "lihv";
    }
    if (key === "liion" || key === "lithiumion" || key === "nmc" || key === "liionnmc") {
      return "liion";
    }
    if (key === "lfp" || key === "lifepo4") {
      return "lfp";
    }
    return "lipo";
  }

  function batteryTypeId(value) {
    var idMap = { lipo: 0, lihv: 1, liion: 2, lfp: 3 };
    return idMap[normalizeBatteryTypeKey(value)];
  }

  function normalizeAeroShape(value) {
    var raw = String(value === null || typeof value === "undefined" ? "2" : value).toLowerCase();
    return raw === "custom" || /^[0-4]$/.test(raw) ? raw : "2";
  }

  function aeroPresetCoef(shape) {
    var map = { "0": 1.8, "1": 2.1, "2": 2.4, "3": 2.7, "4": 3.0 };
    return typeof map[shape] !== "undefined" ? map[shape] : 2.4;
  }

  function normalizedAeroCoef(shape, value) {
    shape = normalizeAeroShape(shape);
    return shape === "custom" ? clampNumber(value, 2.4, 0.1, 10) : aeroPresetCoef(shape);
  }

  function formatAeroValue(shape, coef) {
    shape = normalizeAeroShape(shape);
    return (aeroShapeNames[shape] || shape) + " (" + normalizedAeroCoef(shape, coef) + ")";
  }

  function getPageParams() {
    return {
      copter_type: jQuery("#reCopterType").val() || "4:1",
      weight_sign: intOrDefault(jQuery("#inTWeightOp").val(), 1),
      total_weight: numberOrDefault(jQuery("#reTotWei").val(), 0.5),
      hover_time: numberOrDefault(jQuery("#reHovTime").val(), 17),
      altitude: numberOrDefault(jQuery("#reAlt").val(), 50),
      aero_shape: normalizeAeroShape(jQuery("#reAeroShape").val()),
      aero_coef: normalizedAeroCoef(jQuery("#reAeroShape").val(), jQuery("#reAeroCoef").val()),
      design_purpose: intOrDefault(jQuery("#reDesignOp").val(), 0),
      battery_type: normalizeBatteryTypeKey(jQuery("#reBatType").val()),
      data_source: intOrDefault(jQuery("#selectDatabaType").val(), 0)
    };
  }

  function formatParamValue(key, value) {
    if (key === "copter_type") {
      return copterNames[value] || value;
    }
    if (key === "weight_sign") {
      return weightSignNames[value] || value;
    }
    if (key === "total_weight") {
      return value + " kg";
    }
    if (key === "hover_time") {
      return value + " min";
    }
    if (key === "altitude") {
      return value + " m";
    }
    if (key === "aero_shape") {
      var shape = normalizeAeroShape(value);
      var coef = state.params && state.params.aero_coef;
      return formatAeroValue(shape, coef);
    }
    if (key === "design_purpose") {
      return purposeNames[value] || value;
    }
    if (key === "battery_type") {
      return batteryTypeNames[normalizeBatteryTypeKey(value)] || value;
    }
    if (key === "data_source") {
      return dataSourceNames[value] || value;
    }
    return value;
  }

  function preferenceLevelName(value) {
    var n = intOrDefault(value, 50);
    if (n <= 0) {
      return uiTextValue("off");
    }
    if (n <= 30) {
      return uiTextValue("low");
    }
    if (n <= 60) {
      return uiTextValue("medium");
    }
    if (n <= 85) {
      return uiTextValue("high");
    }
    return uiTextValue("priority");
  }

  function preferenceLevelCode(value) {
    var n = intOrDefault(value, 50);
    if (n <= 0) {
      return "off";
    }
    if (n <= 30) {
      return "low";
    }
    if (n <= 60) {
      return "medium";
    }
    if (n <= 85) {
      return "high";
    }
    return "priority";
  }

  function collectPreferenceLevels() {
    var defs = preferenceDefs();
    var levels = {};
    var labelsByKey = {};
    for (var i = 0; i < defs.length; i++) {
      var raw = jQuery("#selectionV2Slider_" + defs[i].key).val();
      var value = intOrDefault(raw, 50);
      levels[defs[i].key] = preferenceLevelCode(value);
      labelsByKey[defs[i].key] = {
        label: defs[i].label,
        level: preferenceLevelName(value)
      };
    }
    return {
      levels: levels,
      labelsByKey: labelsByKey
    };
  }

  function convertWeight(value, unit) {
    var n = numberOrDefault(value, null);
    if (n === null) {
      return null;
    }
    if (unit && /^(g|克)$/i.test(unit)) {
      return Math.round(n / 10) / 100;
    }
    return n;
  }

  function matchWeight(text, patterns) {
    for (var i = 0; i < patterns.length; i++) {
      var match = patterns[i].exec(text);
      if (match) {
        return convertWeight(match[1], match[2]);
      }
    }
    return null;
  }

  function matchNumber(text, patterns) {
    for (var i = 0; i < patterns.length; i++) {
      var match = patterns[i].exec(text);
      if (match) {
        return numberOrDefault(match[1], null);
      }
    }
    return null;
  }

  function inferAeroFromText(text, currentShape, currentCoef) {
    var lower = String(text || "").toLowerCase();
    var result = {
      aero_shape: normalizeAeroShape(currentShape),
      aero_coef: normalizedAeroCoef(currentShape, currentCoef)
    };
    var coefMatch = /(?:气动阻力系数|阻力系数|drag\s*coefficient|aero(?:dynamic)?\s*coefficient)[^\d]{0,12}(\d+(?:\.\d+)?)/i.exec(lower);
    if (coefMatch) {
      result.aero_shape = "custom";
      result.aero_coef = normalizedAeroCoef("custom", coefMatch[1]);
    } else if (/大尺寸外露负载|大型外露负载|明显迎风结构|气动很差|very\s*poor\s*aero|large\s*exposed\s*payload/i.test(lower)) {
      result.aero_shape = "4";
      result.aero_coef = 3.0;
    } else if (/外挂电池|外置电池|外挂云台|外置云台|外挂相机|外置相机|较大任务载荷|气动较差|poor\s*aero|external\s*(battery|gimbal|camera)/i.test(lower)) {
      result.aero_shape = "3";
      result.aero_coef = 2.7;
    } else if (/流线型|气动非常好|气动优秀|excellent\s*aero|streamlined/i.test(lower)) {
      result.aero_shape = "0";
      result.aero_coef = 1.8;
    } else if (/封闭机身|表面平滑|无外挂|气动良好|good\s*aero|enclosed\s*(body|fuselage)|smooth\s*(body|surface)/i.test(lower)) {
      result.aero_shape = "1";
      result.aero_coef = 2.1;
    } else if (/普通开放机架|常规开放机架|常规布局|气动一般|medium\s*aero|normal\s*open\s*frame/i.test(lower)) {
      result.aero_shape = "2";
      result.aero_coef = 2.4;
    }
    return result;
  }

  function detectExplicitRequirementFields(text) {
    var lower = String(text || "").toLowerCase();
    return {
      keep_current: /保持当前|沿用当前|其他不变|其它不变|不变|keep current|same as current/i.test(lower),
      copter_type: /六旋翼|六轴|四旋翼|四轴|八旋翼|八轴|三旋翼|三轴|x8|y6|共轴|quad|hexa|octo|tri/i.test(lower),
      weight: /载重|载荷|负载|起飞重量|最大起飞|总重|整机|机架\s*\+\s*负载|机架和负载|机架加负载|机架负载|\d+(\.\d+)?\s*(kg|公斤|千克|g|克)/i.test(lower),
      hover_time: /续航|悬停|航时|hover|endurance|\d+(\.\d+)?\s*(分钟|min|mins|minute|minutes)/i.test(lower),
      altitude: /海拔|altitude/i.test(lower),
      aero: /气动|流线型|封闭机身|表面平滑|开放机架|外挂|外置|迎风结构|drag\s*coefficient|aero(?:dynamic)?|streamlined|enclosed\s*(body|fuselage)|open\s*frame|exposed\s*payload/i.test(lower),
      purpose: /巡检|电力|输电|电网|巡线|线路|配送|航拍|测绘|植保|外卖|物流|行业|农业|运输|侦察|侦查|勘探|救援|搜救|高速|竞速|特技|重载|长航时|续航|悬停|inspection|mapping|delivery|cargo|logistics|plant|camera|photo|video|rescue|speed|race|acro|heavy|endurance|hover/i.test(lower),
      battery_type: /li[-\s]?po|lihv|high[-\s]?voltage\s*lipo|li[-\s]?ion|nmc|三元锂|锂离子|lfp|lifepo4|磷酸铁锂/i.test(lower),
      data_source: /完整实测数据库|实测数据库|默认数据库|默认库|所有数据库|全部数据库|complete measured|all databases?|default database/i.test(lower)
    };
  }

  function latestUserSegment(text) {
    var raw = String(text || "");
    var marker = uiTextValue("supplementPrefix");
    var idx = raw.lastIndexOf(marker);
    if (idx >= 0) {
      return raw.substring(idx + marker.length).trim();
    }
    var generic = raw.lastIndexOf("补充信息：");
    if (generic >= 0) {
      return raw.substring(generic + 5).trim();
    }
    return raw.trim();
  }

  function isNewTaskReplacement(text) {
    var lower = String(text || "").toLowerCase();
    var hasMissionWord = /(无人机|多旋翼|四旋翼|六旋翼|八旋翼|巡检|电力|输电|电网|巡线|配送|外卖|快递|物流|货运|运输|城市间|城际|跨城|航拍|测绘|植保|农业|侦察|侦查|勘探|救援|搜救|高速|竞速|特技|重载)/i.test(lower);
    var hasNewTaskVerb = /(我要|我想|需要|想做|要做|帮我|换成|换为|改成|改为|重新|临时换|临时改|做一架|做一个)/i.test(lower);
    var hasConcreteScene = /(城市间|城际|跨城|城市外卖|外卖无人机|配送无人机|货运无人机|物流无人机|电力巡检|电力巡线|线路巡检|行业巡检|巡检无人机|测绘无人机|植保无人机|航拍无人机|救援无人机|搜救无人机|勘探无人机)/i.test(lower);
    var explicit = detectExplicitRequirementFields(text);
    return hasMissionWord && (hasNewTaskVerb || hasConcreteScene || (explicit.copter_type && explicit.purpose));
  }

  function effectiveRequirementText(text) {
    var latest = latestUserSegment(text);
    if (latest && latest !== text && isNewTaskReplacement(latest)) {
      return latest;
    }
    return text;
  }

  function hasMissionProfileIntent(text, params) {
    text = effectiveRequirementText(text);
    var explicit = detectExplicitRequirementFields(text);
    return !explicit.keep_current && explicit.purpose && intOrDefault(params && params.design_purpose, 0) >= 0;
  }

  function missionProfileForText(text, purpose) {
    text = effectiveRequirementText(text);
    var lower = String(text || "").toLowerCase();
    var design = intOrDefault(purpose, 0);
    var profile = jQuery.extend({}, missionProfiles[design] || missionProfiles[0]);
    if (/城市间|城际|跨城|外卖|快递|配送|货运|运输|物流|delivery|cargo|logistics/i.test(lower)) {
      profile = { copter_type: "6:1", weight_sign: 1, total_weight: 2.0, hover_time: 30, altitude: 120, design_purpose: 6 };
    } else if (/电力|输电|电网|巡线|线路巡检|power\s*line|powerline|grid/i.test(lower)) {
      profile = { copter_type: "6:1", weight_sign: 0, total_weight: 4.5, hover_time: 30, altitude: 120, design_purpose: 7 };
    } else if (/测绘|mapping|survey/i.test(lower)) {
      profile = { copter_type: "4:1", weight_sign: 0, total_weight: 3.0, hover_time: 35, altitude: 120, design_purpose: 7 };
    } else if (/航拍|摄影|拍摄|camera|photo|video/i.test(lower)) {
      profile = { copter_type: "4:1", weight_sign: 0, total_weight: 2.0, hover_time: 25, altitude: 100, design_purpose: 3 };
    } else if (/植保|农业|喷洒|农药|plant/i.test(lower)) {
      profile = { copter_type: "6:1", weight_sign: 1, total_weight: 10.0, hover_time: 15, altitude: 20, design_purpose: 5 };
    } else if (/侦查|侦察|勘探|救援|搜救|recon|search|rescue/i.test(lower)) {
      profile = { copter_type: "6:1", weight_sign: 0, total_weight: 3.5, hover_time: 35, altitude: 300, design_purpose: 8 };
    }
    if (typeof profile.design_purpose === "undefined") {
      profile.design_purpose = design;
    }
    return profile;
  }

  function sameNumberValue(a, b) {
    return Math.abs(numberOrDefault(a, 0) - numberOrDefault(b, 0)) < 0.001;
  }

  function replaceInheritedMissionDefaults(params, profileParams, text, current) {
    var explicit = detectExplicitRequirementFields(text);
    if (!hasMissionProfileIntent(text, profileParams) || explicit.keep_current) {
      return params;
    }
    var output = jQuery.extend({}, params || {});
    current = current || getPageParams();
    if (!explicit.copter_type && output.copter_type === current.copter_type) {
      output.copter_type = profileParams.copter_type;
    }
    if (!explicit.weight
      && intOrDefault(output.weight_sign, -1) === intOrDefault(current.weight_sign, -2)
      && sameNumberValue(output.total_weight, current.total_weight)) {
      output.weight_sign = profileParams.weight_sign;
      output.total_weight = profileParams.total_weight;
    }
    if (!explicit.hover_time && sameNumberValue(output.hover_time, current.hover_time)) {
      output.hover_time = profileParams.hover_time;
    }
    if (!explicit.altitude && sameNumberValue(output.altitude, current.altitude)) {
      output.altitude = profileParams.altitude;
    }
    if (!output.preference_levels && profileParams.preference_levels) {
      output.preference_levels = profileParams.preference_levels;
    }
    return output;
  }

  function enforceProfileForImplicitFields(params, profileParams, text) {
    var explicit = detectExplicitRequirementFields(text);
    if (!hasMissionProfileIntent(text, profileParams) || explicit.keep_current) {
      return params;
    }
    var output = jQuery.extend({}, params || {});
    if (!explicit.copter_type && profileParams.copter_type) {
      output.copter_type = profileParams.copter_type;
    }
    if (!explicit.weight) {
      output.weight_sign = profileParams.weight_sign;
      output.total_weight = profileParams.total_weight;
    }
    if (!explicit.hover_time) {
      output.hover_time = profileParams.hover_time;
    }
    if (!explicit.altitude) {
      output.altitude = profileParams.altitude;
    }
    if (typeof profileParams.design_purpose !== "undefined") {
      output.design_purpose = profileParams.design_purpose;
    }
    if (!output.preference_levels && profileParams.preference_levels) {
      output.preference_levels = profileParams.preference_levels;
    }
    return output;
  }

  function parseMissionDetails(text) {
    var details = {};
    var patterns = [
      /(?:飞行距离|航程|距离|单程|往返|全程|总里程|巡线|巡检|配送|flight\s*distance|range|distance|one[- ]way|round[- ]trip)[^\d,，。;；\n]{0,12}(\d+(?:\.\d+)?)\s*(公里|千米|km|米|m)(?![a-zA-Z]|\s*\/|\s*每)/i,
      /(\d+(?:\.\d+)?)\s*(公里|千米|km)(?![a-zA-Z]|\s*\/|\s*每)/i
    ];
    for (var i = 0; i < patterns.length; i++) {
      var match = String(text || "").match(patterns[i]);
      if (!match) { continue; }
      if (/高度|海拔|载重|载荷|负载|重量|续航|悬停|航时|速度|height|altitude|payload|weight|endurance|hover|speed/i.test(match[0])) { continue; }
      var distance = Number(match[1]) / (/^(米|m)$/i.test(match[2]) ? 1000 : 1);
      if (distance > 0 && distance <= 100000) {
        details.flight_distance_km = distance;
        details.flight_distance_kind = /单程|one[- ]way/i.test(text) ? "one_way"
          : (/往返|round[- ]trip/i.test(text) ? "round_trip"
          : (/全程|总里程|总航程|total\s*(distance|range)/i.test(text) ? "total" : "unspecified"));
      }
      break;
    }
    var height = String(text || "").replace(/海拔高度/g, "海拔").match(/(?:飞行高度|离地高度|作业高度|高度|flight\s*height)[^\d,，。;；\n]{0,8}(\d+(?:\.\d+)?)\s*(米|m)(?![a-zA-Z])/i);
    if (height) {
      details.flight_height_m = Number(height[1]);
    }
    return details;
  }

  function parseRequirement(text) {
    var params = getPageParams();
    var raw = effectiveRequirementText(text || "");
    var lower = raw.toLowerCase();
    if (detectExplicitRequirementFields(raw).keep_current && state.params) {
      ["flight_distance_km", "flight_distance_kind", "flight_height_m"].forEach(function (key) {
        if (typeof state.params[key] !== "undefined") { params[key] = state.params[key]; }
      });
    }

    if (/lihv|high[-\s]?voltage\s*lipo/i.test(lower)) {
      params.battery_type = "lihv";
    } else if (/li[-\s]?ion|nmc|三元锂|锂离子/i.test(lower)) {
      params.battery_type = "liion";
    } else if (/lfp|lifepo4|磷酸铁锂/i.test(lower)) {
      params.battery_type = "lfp";
    } else if (/li[-\s]?po/i.test(lower)) {
      params.battery_type = "lipo";
    }

    if (/x8|四轴八桨|共轴八|octo[_\s-]?quad/i.test(lower)) {
      params.copter_type = "4:2";
    } else if (/y6|三轴六桨|共轴六/i.test(lower)) {
      params.copter_type = "3:2";
    } else if (/八旋翼|八轴|octo/i.test(lower)) {
      params.copter_type = "8:1";
    } else if (/六旋翼|六轴|hexa/i.test(lower)) {
      params.copter_type = "6:1";
    } else if (/三旋翼|三轴|tri/i.test(lower)) {
      params.copter_type = "3:1";
    } else if (/四旋翼|四轴|quad/i.test(lower)) {
      params.copter_type = "4:1";
    }

    if (/机架\s*\+\s*负载|机架和负载|机架加负载|机架负载|frame\s*\+\s*payload|frame\s+and\s+payload/i.test(lower)) {
      params.weight_sign = 2;
    } else if (/起飞重量|最大起飞|总重|整机|all[-\s]?up/i.test(lower)) {
      params.weight_sign = 0;
    } else if (/载重|载荷|负载|payload|外卖|快递|配送|货运|运输|物流|城市间|城际|跨城|携带/i.test(lower)) {
      params.weight_sign = 1;
    }

    var payloadWeight = matchWeight(raw, [
      /(?:载重|载荷|负载|payload)[^\d,，。;；\n]{0,12}(\d+(?:\.\d+)?)\s*(kg|公斤|千克|g|克)?(?![\d.a-zA-Z]|公里|千米|米)/i,
      /(\d+(?:\.\d+)?)\s*(kg|公斤|千克|g|克)\s*(?:载重|载荷|负载|payload)/i
    ]);
    var takeoffWeight = matchWeight(raw, [
      /(?:起飞重量|最大起飞|总重|整机|all[-\s]?up)[^\d]{0,12}(\d+(?:\.\d+)?)\s*(kg|公斤|千克|g|克)?/i,
      /(\d+(?:\.\d+)?)\s*(kg|公斤|千克|g|克)\s*(?:起飞重量|总重|整机)/i
    ]);
    var bodyWeight = matchWeight(raw, [
      /(?:机架\s*\+\s*负载|机架和负载|机架加负载|机架负载|frame\s*\+\s*payload|frame\s+and\s+payload)[^\d]{0,12}(\d+(?:\.\d+)?)\s*(kg|公斤|千克|g|克)?/i
    ]);
    var genericWeight = matchWeight(raw, [
      /(\d+(?:\.\d+)?)\s*(kg|公斤|千克|g|克)/i
    ]);

    if (payloadWeight !== null) {
      params.total_weight = payloadWeight;
      params.weight_sign = 1;
    } else if (takeoffWeight !== null) {
      params.total_weight = takeoffWeight;
      params.weight_sign = 0;
    } else if (bodyWeight !== null) {
      params.total_weight = bodyWeight;
      params.weight_sign = 2;
    } else if (genericWeight !== null) {
      params.total_weight = genericWeight;
    }

    var hoverTime = matchNumber(raw, [
      /(?:续航|悬停|航时|hover|endurance)[^\d,，。;；\n]{0,12}(\d+(?:\.\d+)?)\s*(?:分钟|minutes|minute|mins|min)?(?![\d.a-zA-Z]|公里|千米|米)/i,
      /(\d+(?:\.\d+)?)\s*(?:分钟|min|mins|minute|minutes)/i
    ]);
    if (hoverTime !== null) {
      params.hover_time = hoverTime;
    }

    var altitude = matchNumber(raw, [
      /(?:海拔|altitude)[^\d-]{0,12}(-?\d+(?:\.\d+)?)\s*(?:m|米)?/i,
      /(-?\d+(?:\.\d+)?)\s*(?:m|米)\s*(?:海拔|altitude)/i
    ]);
    if (altitude !== null) {
      params.altitude = altitude;
    }

    var aero = inferAeroFromText(raw, params.aero_shape, params.aero_coef);
    params.aero_shape = aero.aero_shape;
    params.aero_coef = aero.aero_coef;

    if (/植保|农业|喷洒|农药|plant/i.test(lower)) {
      params.design_purpose = 5;
    } else if (/城市间|城际|跨城|外卖|快递|配送|货运|运输|物流|delivery|cargo|logistics/i.test(lower)) {
      params.design_purpose = 6;
    } else if (/巡检|测绘|电力|inspection|mapping/i.test(lower)) {
      params.design_purpose = 7;
    } else if (/侦查|勘探|救援|搜救|recon|search|rescue/i.test(lower)) {
      params.design_purpose = 8;
    } else if (/航拍|摄影|拍摄|camera|photo|video/i.test(lower)) {
      params.design_purpose = 3;
    } else if (/高速|速度|speed|fast/i.test(lower)) {
      params.design_purpose = 4;
    } else if (/竞速|机动|特技|race|acro/i.test(lower)) {
      params.design_purpose = 2;
    } else if (/重载|大载重|heavy/i.test(lower)) {
      params.design_purpose = 1;
    } else if (/长航时|续航优先|悬停优先|endurance/i.test(lower)) {
      params.design_purpose = 0;
    }

    if (/所有数据库|全部数据库|all databases?/i.test(lower)) {
      params.data_source = 9;
    } else if (/完整实测数据库|实测数据库|默认数据库|默认库|complete measured|default database/i.test(lower)) {
      params.data_source = 0;
    }

    return jQuery.extend(params, parseMissionDetails(raw));
  }

  function inferCompletionParams(text) {
    var raw = effectiveRequirementText(text || "");
    var lower = raw.toLowerCase();
    var params = parseRequirement(raw);
    var current = getPageParams();
    var assumed = [];
    var explicit = detectExplicitRequirementFields(raw);
    var useProfile = hasMissionProfileIntent(raw, params);
    var profile = useProfile ? missionProfileForText(raw, params.design_purpose) : null;

    if (!explicit.copter_type) {
      if (profile && profile.copter_type) {
        params.copter_type = profile.copter_type;
        assumed.push(uiTextValue("assumeFrameProfile") + formatParamValue("copter_type", params.copter_type));
      } else {
        params.copter_type = current.copter_type || "4:1";
        assumed.push(uiTextValue("assumeFrame") + formatParamValue("copter_type", params.copter_type));
      }
    }

    if (!explicit.purpose) {
      params.design_purpose = current.design_purpose || 0;
      assumed.push(uiTextValue("assumePurpose") + formatParamValue("design_purpose", params.design_purpose));
    } else if (profile && typeof profile.design_purpose !== "undefined") {
      params.design_purpose = profile.design_purpose;
      assumed.push(uiTextValue("assumePurposeProfile") + formatParamValue("design_purpose", params.design_purpose));
    }

    if (!explicit.weight) {
      if (profile) {
        params.weight_sign = profile.weight_sign;
        params.total_weight = profile.total_weight;
        assumed.push(uiTextValue("assumeWeightProfile") + formatParamValue("weight_sign", params.weight_sign) + " " + params.total_weight + " kg");
      } else {
        params.weight_sign = 1;
        if (params.copter_type === "6:1" || params.copter_type === "3:2") {
          params.total_weight = 2;
        } else if (params.copter_type === "8:1" || params.copter_type === "4:2") {
          params.total_weight = 4;
        } else {
          params.total_weight = Math.max(0.5, numberOrDefault(current.total_weight, 0.5));
        }
        assumed.push(uiTextValue("assumePayload") + params.total_weight + " kg");
      }
    }

    if (!explicit.hover_time) {
      if (profile) {
        params.hover_time = profile.hover_time;
        assumed.push(uiTextValue("assumeHoverProfile") + params.hover_time + " min");
      } else {
        if (params.design_purpose === 7 || params.design_purpose === 8) {
          params.hover_time = 30;
        } else if (params.design_purpose === 6 || params.design_purpose === 5) {
          params.hover_time = 25;
        } else if (params.copter_type === "6:1" || params.copter_type === "8:1") {
          params.hover_time = 25;
        } else {
          params.hover_time = Math.max(17, numberOrDefault(current.hover_time, 17));
        }
        assumed.push(uiTextValue("assumeHover") + params.hover_time + " min");
      }
    }

    if (!explicit.altitude) {
      if (profile) {
        params.altitude = profile.altitude;
        assumed.push(uiTextValue("assumeAltitudeProfile") + params.altitude + " m");
      } else {
        params.altitude = numberOrDefault(current.altitude, 50);
        assumed.push(uiTextValue("assumeAltitude") + params.altitude + " m");
      }
    }

    if (!explicit.aero) {
      params.aero_shape = current.aero_shape || "2";
      params.aero_coef = normalizedAeroCoef(params.aero_shape, current.aero_coef);
      assumed.push(uiTextValue("assumeAero") + formatAeroValue(params.aero_shape, params.aero_coef));
    }

    if (!explicit.data_source) {
      params.data_source = current.data_source || 0;
      assumed.push(uiTextValue("assumeData") + formatParamValue("data_source", params.data_source));
    }
    if (!explicit.battery_type) {
      params.battery_type = current.battery_type || "lipo";
    }

    params.preference_levels = inferCompletionPreferenceLevels(raw, params);

    return {
      params: normalizeAiParams(params, current),
      assumptions: assumed
    };
  }

  function preferenceLabelFromCode(level) {
    level = String(level || "").toLowerCase();
    if (level === "off" || level === "none") {
      return uiTextValue("off");
    }
    if (level === "low") {
      return uiTextValue("low");
    }
    if (level === "medium" || level === "mid") {
      return uiTextValue("medium");
    }
    if (level === "high") {
      return uiTextValue("high");
    }
    if (level === "priority" || level === "top") {
    return uiTextValue("priority");
    }
    return uiTextValue("medium");
  }

  function getDisplayPreferenceLabels(params) {
    var defs = preferenceDefs();
    var labelsByKey = {};
    if (params && params.preference_levels && typeof params.preference_levels === "object") {
      var levels = resolvedPreferenceLevels(params);
      for (var i = 0; i < defs.length; i++) {
        labelsByKey[defs[i].key] = {
          label: defs[i].label,
          level: preferenceLabelFromCode(levels[defs[i].key])
        };
      }
      return labelsByKey;
    }
    return collectPreferenceLevels().labelsByKey;
  }

  function resolvedPreferenceLevels(params) {
    var levels = inferCompletionPreferenceLevels("", params);
    var saved = params.preference_levels || {};
    preferenceDefs().forEach(function (def) {
      if (saved[def.key]) { levels[def.key] = saved[def.key]; }
    });
    if (!saved.endurance && saved.efficiency) { levels.endurance = saved.efficiency; }
    return levels;
  }

  function inferCompletionPreferenceLevels(text, params) {
    var lower = String(text || "").toLowerCase();
    var purposeDefaults = {
      0: { endurance: "priority", payload: "low", agility: "low", safety: "medium", lightweight: "high", cost_effectiveness: "off" },
      1: { endurance: "low", payload: "priority", agility: "low", safety: "high", lightweight: "low", cost_effectiveness: "off" },
      2: { endurance: "low", payload: "off", agility: "priority", safety: "priority", lightweight: "high", cost_effectiveness: "off" },
      3: { endurance: "high", payload: "medium", agility: "medium", safety: "high", lightweight: "medium", cost_effectiveness: "off" },
      4: { endurance: "low", payload: "off", agility: "priority", safety: "high", lightweight: "high", cost_effectiveness: "off" },
      5: { endurance: "medium", payload: "priority", agility: "low", safety: "high", lightweight: "low", cost_effectiveness: "off" },
      6: { endurance: "medium", payload: "high", agility: "low", safety: "high", lightweight: "low", cost_effectiveness: "off" },
      7: { endurance: "high", payload: "medium", agility: "medium", safety: "high", lightweight: "medium", cost_effectiveness: "off" },
      8: { endurance: "high", payload: "low", agility: "medium", safety: "high", lightweight: "medium", cost_effectiveness: "off" }
    };
    var design = intOrDefault(params.design_purpose, 0);
    var base = purposeDefaults[design] || purposeDefaults[0];
    var levels = {
      endurance: base.endurance,
      payload: base.payload,
      agility: base.agility,
      safety: base.safety,
      lightweight: base.lightweight,
      cost_effectiveness: base.cost_effectiveness
    };
    var ranks = { off: 0, low: 1, medium: 2, high: 3, priority: 4 };
    function promote(key, level) {
      if (ranks[level] > ranks[levels[key]]) {
        levels[key] = level;
      }
    }
    var weight = parseFloat(params.total_weight);
    var hover = parseFloat(params.hover_time);
    var altitude = parseFloat(params.altitude);
    if (isFinite(weight) && weight >= 8) {
      promote("safety", "high");
      if (design === 1 || design === 5 || design === 6) {
        promote("payload", weight >= 20 ? "priority" : "high");
      }
    }
    if (/安全|余量|保守|可靠|稳/i.test(lower) || params.copter_type === "6:1" || params.copter_type === "8:1") {
      promote("safety", "high");
    }
    if (isFinite(hover) && hover >= 30) {
      promote("endurance", "priority");
    }
    if (isFinite(altitude) && altitude >= 2000) {
      promote("safety", "priority");
    } else if (isFinite(altitude) && altitude >= 500) {
      promote("safety", "high");
    }
    if (/续航|长航时|悬停|巡检|测绘|电力/i.test(lower)) {
      promote("endurance", "high");
    }
    if (/载重|载荷|负载|重载|货运|运输|物流|配送|外卖|城市间|城际|跨城/i.test(lower)) {
      promote("payload", "high");
    }
    if (/更长续航|续航优先/i.test(lower)) {
      promote("endurance", "priority");
    }
    if (/更大载重|载重优先|大载荷/i.test(lower)) {
      promote("payload", "priority");
    }
    if (/轻量|便携|小型|紧凑|轴距小|compact|portable/i.test(lower)) {
      promote("lightweight", "high");
    }
    if (/整机轻|更轻|轻一些|轻一点/i.test(lower)) {
      promote("lightweight", "priority");
    }
    if (/效率|省电|能耗/i.test(lower)) {
      promote("endurance", "high");
    }
    if (/灵活|机动|敏捷|agility|agile|maneuverab/i.test(lower)) {
      promote("agility", "priority");
    }
    if (/性价比|预算|便宜|成本|价格|划算|cost[ -]?effective|budget|affordable|price/i.test(lower)) {
      promote("cost_effectiveness", "priority");
      params.data_source = 9;
    }
    return levels;
  }

  function renderParams() {
    var params = state.params || getPageParams();
    var fields = [
      { key: "copter_type", label: labels.copter_type },
      { key: "weight_sign", label: labels.weight_sign },
      { key: "total_weight", label: weightValueLabels[params.weight_sign] || labels.total_weight },
      { key: "hover_time", label: labels.hover_time },
      { key: "altitude", label: labels.altitude },
      { key: "aero_shape", label: labels.aero_shape },
      { key: "design_purpose", label: labels.design_purpose },
      { key: "battery_type", label: labels.battery_type },
      { key: "data_source", label: labels.data_source }
    ];
    var html = "";
    for (var i = 0; i < fields.length; i++) {
      html += '<div class="uav-assistant-param-item">';
      html += '<div class="uav-assistant-param-label">' + fields[i].label + '</div>';
      var displayValue = fields[i].key === "aero_shape"
        ? formatAeroValue(params.aero_shape, params.aero_coef)
        : formatParamValue(fields[i].key, params[fields[i].key]);
      html += '<div class="uav-assistant-param-value">' + displayValue + '</div>';
      html += '</div>';
    }
    jQuery(".uav-assistant-param-grid").html(html);

    var pref = getDisplayPreferenceLabels(params);
    var prefHtml = "";
    var prefKeys = preferenceDefs().map(function (def) { return def.key; });
    for (var j = 0; j < prefKeys.length; j++) {
      var item = pref[prefKeys[j]];
      prefHtml += '<div class="uav-assistant-pref-item">';
      prefHtml += '<span class="uav-assistant-pref-label">' + item.label + '</span>';
      prefHtml += '<span class="uav-assistant-pref-value">' + item.level + '</span>';
      prefHtml += '</div>';
    }
    jQuery(".uav-assistant-pref-grid").html(prefHtml);
  }
  function escapeHtml(text) {
    return String(text || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function renderMessageText($msg, text) {
    var safeText = escapeHtml(text);
    $msg.html(safeText.replace(/\n/g, "<br>"));
  }

  function messageTextForKey(key, arg) {
    if (key === "explainCurrentResults") {
      return buildCurrentResultExplanation();
    }
    if (key === "parseFallbackPrefix") {
      return uiTextValue("parseFallbackPrefix") + (arg || "");
    }
    return uiTextValue(key);
  }

  function statusTextForKey(key, arg) {
    if (!key) {
      return "";
    }
    if (key === "parseFallbackPrefix") {
      return uiTextValue("parseFallbackPrefix") + (arg || "");
    }
    return uiTextValue(key);
  }

  function addMessage(type, text, meta) {
    var $msg = jQuery('<div class="uav-assistant-message"></div>');
    $msg.addClass(type);
    if (meta && meta.key) {
      $msg.attr("data-i18n-key", meta.key);
      $msg.data("i18nArg", meta.arg || "");
    }
    renderMessageText($msg, text);
    jQuery(".uav-assistant-messages").append($msg);
    var box = jQuery(".uav-assistant-messages").get(0);
    box.scrollTop = box.scrollHeight;
  }

  function addI18nMessage(type, key, arg) {
    addMessage(type, messageTextForKey(key, arg), { key: key, arg: arg || "" });
  }

  /* 「正在思考」气泡：以助手消息的形式插入对话流。
     原先等待提示只有输入框下方一行小字，在消息区之外，用户基本注意不到。
     key 为状态文案键：信息完整走 understanding，信息不全走 completionLoading。 */
  function showTypingIndicator(key) {
    hideTypingIndicator();
    var textKey = key || "understanding";
    var $tip = jQuery('<div class="uav-assistant-message assistant uav-assistant-typing"></div>');
    $tip.attr("data-typing-key", textKey);
    $tip.append(jQuery('<span class="uav-assistant-typing-text"></span>').text(uiTextValue(textKey)));
    $tip.append('<span class="uav-assistant-typing-dots"><i></i><i></i><i></i></span>');
    jQuery(".uav-assistant-messages").append($tip);
    jQuery(".uav-assistant-send").prop("disabled", true);
    var box = jQuery(".uav-assistant-messages").get(0);
    if (box) {
      box.scrollTop = box.scrollHeight;
    }
  }

  function hideTypingIndicator() {
    jQuery(".uav-assistant-typing").remove();
    jQuery(".uav-assistant-send").prop("disabled", false);
  }

  function refreshTranslatableMessages() {
    jQuery(".uav-assistant-message[data-i18n-key]").not(".uav-assistant-confirm-card").each(function () {
      var $msg = jQuery(this);
      renderMessageText($msg, messageTextForKey($msg.attr("data-i18n-key"), $msg.data("i18nArg") || ""));
    });
  }

  function formatCompactNumber(value) {
    var n = numberOrDefault(value, null);
    if (n === null) {
      return "";
    }
    return String(Math.round(n * 10) / 10).replace(/\.0$/, "");
  }

  function completionAssumptionsForSource(source, text, params) {
    if (source === "ai") {
      var notes = [uiTextValue("assumeAiModel")];
      if (params && typeof params.total_weight_min === "number" && typeof params.total_weight_max === "number") {
        notes.push(uiTextValue("assumeAiWeightRange")
          .replace("{range}", formatCompactNumber(params.total_weight_min) + "-" + formatCompactNumber(params.total_weight_max))
          .replace("{value}", formatCompactNumber(params.total_weight)));
      }
      return notes;
    }
    return text ? inferCompletionParams(text).assumptions : [];
  }

  function addCompletionConfirmation(params, assumptions, source, sourceNotice, sourceNoticeType) {
    jQuery(".uav-assistant-confirm-card:not(.is-resolved)").remove();
    state.pendingCompletionParams = params;
    state.pendingCompletionAssumptions = assumptions || [];
    state.pendingCompletionSource = source || "local";
    var sourceText = source === "ai" ? uiTextValue("aiCompletionTitle") : uiTextValue("localCompletionTitle");
    var fields = [
      [labels.copter_type, formatParamValue("copter_type", params.copter_type)],
      [labels.weight_sign, formatParamValue("weight_sign", params.weight_sign)],
      [weightValueLabels[params.weight_sign] || labels.total_weight, formatParamValue("total_weight", params.total_weight)],
      [labels.hover_time, formatParamValue("hover_time", params.hover_time)],
      [labels.altitude, formatParamValue("altitude", params.altitude)],
      [labels.aero_shape, formatAeroValue(params.aero_shape, params.aero_coef)],
      [labels.design_purpose, formatParamValue("design_purpose", params.design_purpose)],
      [labels.battery_type, formatParamValue("battery_type", params.battery_type)],
      [labels.data_source, formatParamValue("data_source", params.data_source)]
    ];
    var html = "";
    if (sourceNotice) {
      var noticeTitle = sourceNoticeType === "ip_blocked"
        ? uiTextValue("aiIpBlockedTitle")
        : uiTextValue("aiRateLimitTitle");
      html += '<div class="uav-assistant-service-warning" role="alert">';
      html += '<span class="uav-assistant-service-warning-icon" aria-hidden="true">!</span>';
      html += '<div><strong>' + escapeHtml(noticeTitle) + '</strong>';
      html += '<div class="uav-assistant-service-warning-text">' + escapeHtml(sourceNotice) + '</div></div>';
      html += '</div>';
    } else {
      html += '<div class="uav-assistant-confirm-title">' + escapeHtml(sourceText) + '</div>';
    }
    html += '<div class="uav-assistant-confirm-grid">';
    for (var i = 0; i < fields.length; i++) {
      html += '<div class="uav-assistant-confirm-item"><span>' + escapeHtml(fields[i][0]) + '</span><strong>' + escapeHtml(fields[i][1]) + '</strong></div>';
    }
    html += '</div>';
    if (assumptions && assumptions.length) {
      html += '<div class="uav-assistant-confirm-note">' + uiTextValue("completionNotePrefix") + escapeHtml(assumptions.join(currentLang() === "en" ? "; " : "；")) + '</div>';
    }
    html += '<div class="uav-assistant-confirm-actions">';
    html += '<button type="button" class="uav-assistant-confirm-yes">' + uiTextValue("confirmYes") + '</button>';
    html += '<button type="button" class="uav-assistant-confirm-no">' + uiTextValue("confirmNo") + '</button>';
    html += '</div>';
    var cardClass = "uav-assistant-message assistant uav-assistant-confirm-card"
      + (sourceNotice ? " has-service-warning" : "");
    var $msg = jQuery('<div class="' + cardClass + '"></div>').html(html);
    jQuery(".uav-assistant-messages").append($msg);
    var box = jQuery(".uav-assistant-messages").get(0);
    box.scrollTop = box.scrollHeight;
  }

  function cloneParams(params) {
    return jQuery.extend(true, {}, params || {});
  }

  function buildLocalParameterOptions(params) {
    var balanced = cloneParams(params);
    var endurance = cloneParams(params);
    var value = cloneParams(params);
    balanced.option_id = "balanced";
    endurance.option_id = "endurance";
    value.option_id = "value";
    balanced.data_source = 9;
    balanced.preference_levels = {
      endurance: "high", payload: "medium", agility: "medium",
      safety: "high", lightweight: "medium", cost_effectiveness: "off"
    };
    if (params.preference_levels) {
      balanced.preference_levels = resolvedPreferenceLevels(params);
    }
    endurance.data_source = 9;
    endurance.preference_levels = resolvedPreferenceLevels(endurance);
    endurance.preference_levels.endurance = "priority";
    endurance.preference_levels.payload = "low";
    endurance.preference_levels.agility = "low";
    endurance.preference_levels.lightweight = "high";
    endurance.preference_levels.safety = "high";
    endurance.preference_levels.cost_effectiveness = "off";
    value.data_source = 9;
    value.preference_levels = {
      endurance: "high", payload: "medium", agility: "medium",
      safety: "high", lightweight: "medium", cost_effectiveness: "priority"
    };
    return [balanced, endurance, value];
  }

  function normalizeParameterOptions(rawOptions, fallbackParams) {
    var fallback = buildLocalParameterOptions(fallbackParams);
    if (!rawOptions || !rawOptions.length) {
      return fallback;
    }
    var result = [];
    for (var i = 0; i < rawOptions.length; i++) {
      var raw = rawOptions[i] && rawOptions[i].requirements ? rawOptions[i].requirements : rawOptions[i];
      var normalized = normalizeAiParams(raw, fallback[Math.min(i, fallback.length - 1)]);
      normalized.option_id = (rawOptions[i] && rawOptions[i].id) || raw.option_id || fallback[Math.min(i, fallback.length - 1)].option_id;
      result.push(normalized);
    }
    return result.length ? result : fallback;
  }

  function optionText(id, suffix) {
    var prefix = id === "endurance" ? "optionEndurance" : ((id === "value" || id === "capacity") ? "optionCapacity" : "optionBalanced");
    return uiTextValue(prefix + (suffix || ""));
  }

  function addParameterOptions(options, source, sourceNotice) {
    resolveCompletionCards();
    state.pendingOptions = options || [];
    var html = '<div class="uav-assistant-confirm-title">' + escapeHtml(uiTextValue("optionsTitle")) + '</div>';
    if (sourceNotice) {
      html += '<div class="uav-assistant-option-notice">' + escapeHtml(sourceNotice) + '</div>';
    }
    html += '<div class="uav-assistant-option-list">';
    for (var i = 0; i < state.pendingOptions.length; i++) {
      var params = state.pendingOptions[i];
      var id = params.option_id || (i === 1 ? "endurance" : (i === 2 ? "capacity" : "balanced"));
      var weightLabel = weightValueLabels[params.weight_sign] || labels.total_weight;
      html += '<section class="uav-assistant-option">';
      html += '<div class="uav-assistant-option-head"><strong>' + escapeHtml(optionText(id, "")) + '</strong><span>' + (i + 1) + '</span></div>';
      html += '<p>' + escapeHtml(optionText(id, "Desc")) + '</p>';
      html += '<div class="uav-assistant-option-specs">';
      html += '<span>' + escapeHtml(formatParamValue("copter_type", params.copter_type)) + '</span>';
      html += '<span>' + escapeHtml(weightLabel + " " + formatParamValue("total_weight", params.total_weight)) + '</span>';
      html += '<span>' + escapeHtml(formatParamValue("hover_time", params.hover_time)) + '</span>';
      html += '<span>' + escapeHtml(formatParamValue("altitude", params.altitude)) + '</span>';
      html += '<span>' + escapeHtml(formatParamValue("battery_type", params.battery_type)) + '</span>';
      html += '</div>';
      html += '<button type="button" class="uav-assistant-option-choose" data-option-index="' + i + '">' + escapeHtml(uiTextValue("optionChoose")) + '</button>';
      html += '</section>';
    }
    html += '</div>';
    var $msg = jQuery('<div class="uav-assistant-message assistant uav-assistant-confirm-card uav-assistant-options-card"></div>').html(html);
    jQuery(".uav-assistant-messages").append($msg);
    var box = jQuery(".uav-assistant-messages").get(0);
    if (box) { box.scrollTop = box.scrollHeight; }
  }

  function resolveCompletionCards() {
    jQuery(".uav-assistant-confirm-card").addClass("is-resolved").find("button").prop("disabled", true);
  }

  function rerenderPendingCompletionCard() {
    if (!state.pendingCompletionParams) {
      return;
    }
    var assumptions = state.pendingCompletionAssumptions;
    if (state.pendingCompletionText) {
      assumptions = completionAssumptionsForSource(state.pendingCompletionSource, state.pendingCompletionText, state.pendingCompletionParams);
    }
    jQuery(".uav-assistant-confirm-card:not(.is-resolved)").remove();
    addCompletionConfirmation(state.pendingCompletionParams, assumptions, state.pendingCompletionSource);
  }

  function setStatus(text, meta) {
    var $status = jQuery(".uav-assistant-status");
    if (meta && meta.key) {
      $status.attr("data-i18n-key", meta.key);
      $status.data("i18nArg", meta.arg || "");
    } else {
      $status.removeAttr("data-i18n-key");
      $status.removeData("i18nArg");
    }
    $status.text(text || "");
  }

  function setI18nStatus(key, arg) {
    setStatus(statusTextForKey(key, arg), { key: key, arg: arg || "" });
  }

  function refreshTranslatableStatus() {
    var $status = jQuery(".uav-assistant-status[data-i18n-key]");
    if ($status.length) {
      $status.text(statusTextForKey($status.attr("data-i18n-key"), $status.data("i18nArg") || ""));
    }
  }

  function showSolutionMessageFromTop(message) {
    var panel = jQuery(".uav-assistant-panel").get(0);
    var messages = jQuery(".uav-assistant-messages").get(0);
    if (!panel || !messages || !message) {
      return;
    }
    window.setTimeout(function () {
      panel.scrollTop = 0;
      messages.scrollTop = Math.max(0, message.offsetTop - 8);
      var nav = document.querySelector(".fe-nav");
      var navHeight = nav ? nav.getBoundingClientRect().height : 0;
      var targetTop = window.pageYOffset + panel.getBoundingClientRect().top - navHeight - 12;
      window.scrollTo(0, Math.max(0, targetTop));
    }, 40);
  }

  function getPointerPoint(event) {
    var original = event.originalEvent || event;
    var source = original;
    if (original.touches && original.touches.length) {
      source = original.touches[0];
    } else if (original.changedTouches && original.changedTouches.length) {
      source = original.changedTouches[0];
    }
    return {
      x: source.clientX || 0,
      y: source.clientY || 0
    };
  }

  function clampAssistantPosition(left, top) {
    var panel = jQuery(".uav-assistant-panel").get(0);
    var rect = panel ? panel.getBoundingClientRect() : { width: 620, height: 620 };
    var margin = 10;
    var viewportWidth = Math.max(document.documentElement.clientWidth || 0, window.innerWidth || 0);
    var viewportHeight = Math.max(document.documentElement.clientHeight || 0, window.innerHeight || 0);
    var panelWidth = Math.min(rect.width || 620, Math.max(120, viewportWidth - margin * 2));
    var panelHeight = Math.min(rect.height || 620, Math.max(120, viewportHeight - margin * 2));
    var maxLeft = Math.max(margin, viewportWidth - panelWidth - margin);
    var maxTop = Math.max(margin, viewportHeight - panelHeight - margin);
    return {
      left: Math.min(Math.max(left, margin), maxLeft),
      top: Math.min(Math.max(top, margin), maxTop)
    };
  }

  function applyAssistantPosition(left, top, persist) {
    var pos = clampAssistantPosition(left, top);
    jQuery(".uav-assistant-root").css({
      left: Math.round(pos.left) + "px",
      top: Math.round(pos.top) + "px",
      right: "auto",
      bottom: "auto"
    });
    if (persist && window.localStorage) {
      try {
        window.localStorage.setItem(assistantPositionKey, JSON.stringify(pos));
      } catch (e) {}
    }
  }

  function resetAssistantLauncherPosition() {
    jQuery(".uav-assistant-root").css({
      left: "",
      top: "",
      right: "",
      bottom: ""
    });
  }

  function restoreAssistantPosition() {
    if (!window.localStorage) {
      return;
    }
    try {
      var raw = window.localStorage.getItem(assistantPositionKey);
      if (!raw) {
        return;
      }
      var pos = JSON.parse(raw);
      if (typeof pos.left === "number" && typeof pos.top === "number") {
        applyAssistantPosition(pos.left, pos.top, false);
      }
    } catch (e) {}
  }

  function keepAssistantInViewport() {
    var root = jQuery(".uav-assistant-root").get(0);
    if (!root || !jQuery(root).hasClass("is-open")) {
      return;
    }
    var rect = root.getBoundingClientRect();
    if (isNaN(rect.left) || isNaN(rect.top)) {
      return;
    }
    applyAssistantPosition(rect.left, rect.top, true);
  }

  function moveAssistantDrag(event) {
    if (!assistantDrag.active) {
      return;
    }
    var point = getPointerPoint(event);
    applyAssistantPosition(
      assistantDrag.startLeft + point.x - assistantDrag.startX,
      assistantDrag.startTop + point.y - assistantDrag.startY,
      false
    );
    event.preventDefault();
  }

  function endAssistantDrag() {
    if (!assistantDrag.active) {
      return;
    }
    assistantDrag.active = false;
    jQuery(document).off(".uavAssistantDrag");
    jQuery(".uav-assistant-root").removeClass("is-dragging");
    var root = jQuery(".uav-assistant-root").get(0);
    if (root) {
      var rect = root.getBoundingClientRect();
      applyAssistantPosition(rect.left, rect.top, true);
    }
  }

  function beginAssistantDrag(event) {
    if (event.which && event.which !== 1) {
      return;
    }
    if (jQuery(event.target).closest(".uav-assistant-close").length) {
      return;
    }
    var root = jQuery(".uav-assistant-root").get(0);
    if (!root) {
      return;
    }
    var rect = root.getBoundingClientRect();
    var point = getPointerPoint(event);
    assistantDrag.active = true;
    assistantDrag.startX = point.x;
    assistantDrag.startY = point.y;
    assistantDrag.startLeft = rect.left;
    assistantDrag.startTop = rect.top;
    applyAssistantPosition(rect.left, rect.top, false);
    jQuery(".uav-assistant-root").addClass("is-dragging");
    jQuery(document)
      .on("mousemove.uavAssistantDrag touchmove.uavAssistantDrag", moveAssistantDrag)
      .on("mouseup.uavAssistantDrag touchend.uavAssistantDrag touchcancel.uavAssistantDrag", endAssistantDrag);
    event.preventDefault();
  }

  function initAssistantDrag() {
    jQuery(".uav-assistant-header").on("mousedown touchstart", beginAssistantDrag);
    jQuery(window).on("resize", keepAssistantInViewport);
  }

  function fillPage(params) {
    var finalParams = params || state.params || getPageParams();
    if (finalParams.preference_levels
        && finalParams.preference_levels.cost_effectiveness
        && finalParams.preference_levels.cost_effectiveness !== "off") {
      finalParams.data_source = 9;
    }
    var $copter = jQuery("#reCopterType");
    if ($copter.find('option[value="' + finalParams.copter_type + '"]').length) {
      $copter.val(finalParams.copter_type);
    }
    jQuery("#inTWeightOp").val(String(finalParams.weight_sign));
    jQuery("#reTotWei").val(clampNumber(finalParams.total_weight, 0.5, 0.5, 150));
    jQuery("#reHovTime").val(clampNumber(finalParams.hover_time, 17, 0.1, 200));
    jQuery("#reAlt").val(clampNumber(finalParams.altitude, 50, -1500, 10000));
    var aeroShape = normalizeAeroShape(finalParams.aero_shape);
    jQuery("#reAeroShape").val(aeroShape).trigger("change");
    jQuery("#reAeroCoef").val(normalizedAeroCoef(aeroShape, finalParams.aero_coef));
    jQuery("#reDesignOp").val(String(finalParams.design_purpose));
    jQuery("#reBatType").val(String(batteryTypeId(finalParams.battery_type)));
    jQuery("#selectDatabaType").val(String(finalParams.data_source));

    jQuery("#reCopterType,#inTWeightOp,#reTotWei,#reHovTime,#reAlt,#reAeroShape,#reDesignOp,#reBatType,#selectDatabaType").trigger("change");
    jQuery("#inTWeightOp,#reTotWei").trigger("input");
    setI18nStatus("paramsFilled");
  }

  function applyUnifiedV2PreferenceForParams(params) {
    if (!isUnifiedV2Mode()) {
      return false;
    }
    var applied = false;
    if (typeof window.selectionV2SmartSuggestForMission === "function") {
      applied = window.selectionV2SmartSuggestForMission(params || state.params || getPageParams());
    }
    if (params && params.preference_levels && typeof window.selectionV2ApplyPreferenceLevels === "function") {
      if (window.selectionV2ApplyPreferenceLevels(resolvedPreferenceLevels(params), "smart_suggest")) {
        return true;
      }
    }
    return applied;
  }

  function fillAndCalculate() {
    newRequestId();
    resetFeedbackState();
    fillPage();
    var appliedPreference = applyUnifiedV2PreferenceForParams(state.params || getPageParams());
    renderParams();
    if (appliedPreference) {
      setI18nStatus("statusApplySmart");
    } else {
      setI18nStatus("statusApplyNormal");
    }
    window.setTimeout(function () {
      if (typeof window.ReCalc === "function") {
        window.ReCalc();
      } else {
        setI18nStatus("statusNoRecalc");
        return;
      }
      waitForResultRows(function (hasRows) {
        renderParams();
        addI18nMessage("assistant", "calcDoneMessage");
        if (hasRows) {
          explainCurrentResults();
          jQuery(".uav-assistant-feedback").show();
        }
        setI18nStatus("calcDoneStatus");
        scrollPanelToBottom();
      }, 6000);
    }, 120);
  }

  function hasResultRows() {
    return collectCurrentResultSummary().result_count > 0;
  }

  function waitForResultRows(done, timeoutMs) {
    var started = new Date().getTime();
    function tick() {
      var hasRows = hasResultRows();
      if (hasRows || new Date().getTime() - started >= timeoutMs) {
        done(hasRows);
        return;
      }
      window.setTimeout(tick, 250);
    }
    window.setTimeout(tick, 300);
  }

  function collectCurrentResultSummary() {
    var rows = [];
    jQuery(".reShowInfo").each(function () {
      var cells = [];
      jQuery(this).find("td").each(function () {
        cells.push(jQuery.trim(jQuery(this).text()));
      });
      if (cells.length >= 9 && cells[1]) {
        rows.push(cells);
      }
    });

    var result = {
      result_count: rows.length
    };
    if (rows.length > 0) {
      result.top1_motor = rows[0][1] || "";
      result.top1_esc = rows[0][2] || "";
      result.top1_prop = rows[0][3] || "";
      result.top1_battery = rows[0][4] || "";
      result.top1_frame = rows[0][5] || "";
      result.top1_hover = rows[0][6] || "";
      result.top1_payload_margin = rows[0][7] || "";
      result.top1_speed = rows[0][8] || "";
    }
    return result;
  }

  function buildFeedbackPayload(rating, tags, note) {
    var pref = collectPreferenceLevels();
    var prefJson = "";
    if (typeof window.getSelectionV2PreferenceJson === "function") {
      prefJson = window.getSelectionV2PreferenceJson();
    }
    return {
      version: "2.1",
      session_id: getSessionId(),
      request_id: state.lastRequestId || newRequestId(),
      event: "explicit_feedback",
      feedback: {
        rating: rating,
        tags: tags || [],
        note: note || ""
      },
      mission: state.params || getPageParams(),
      preference: {
        source: window.selectionV2PreferenceSource || "",
        levels: pref.levels,
        pref_json: prefJson
      },
      result: collectCurrentResultSummary()
    };
  }

  function submitFeedback(rating, tags, note) {
    if (!isUnifiedV2Mode()) {
      return;
    }
    if (state.feedbackSubmitted) {
      setI18nStatus("feedbackAlready");
      return;
    }
    var payload = buildFeedbackPayload(rating, tags, note);
    setI18nStatus("feedbackSaving");
    jQuery.ajax({
      type: "POST",
      url: "php/SelectionV2Feedback.php",
      data: JSON.stringify(payload),
      contentType: "application/json; charset=UTF-8",
      dataType: "json",
      success: function (data) {
        if (data && data.success) {
          setI18nStatus("feedbackSaved");
          addI18nMessage("assistant", "feedbackSavedMessage");
          lockFeedbackState();
        } else {
          setI18nStatus("feedbackFailed");
        }
      },
      error: function () {
        setI18nStatus("feedbackFailed");
      }
    });
  }

  function buildCurrentResultExplanation() {
    var rows = [];
    jQuery(".reShowInfo").each(function () {
      var cells = [];
      jQuery(this).find("td").each(function () {
        cells.push(jQuery.trim(jQuery(this).text()));
      });
      if (cells.length >= 9 && cells[1]) {
        rows.push(cells);
      }
    });

    if (!rows.length) {
      return uiTextValue("noResultExplain");
    }

    var top = rows[0];
    var summary = uiTextValue("explainCountPrefix") + rows.length + uiTextValue("explainCountSuffix") + "\n";
    summary += uiTextValue("explainTop") + "\n";
    summary += "- " + uiTextValue("explainMotor") + ": " + top[1] + "\n";
    summary += "- " + uiTextValue("explainEsc") + ": " + top[2] + "\n";
    summary += "- " + uiTextValue("explainProp") + ": " + top[3] + "\n";
    summary += "- " + uiTextValue("explainBattery") + ": " + top[4] + "\n";
    summary += "- " + uiTextValue("explainFrame") + ": " + top[5] + "\n";
    summary += "- " + uiTextValue("explainHover") + ": " + top[6] + "\n";
    summary += "- " + uiTextValue("explainPayloadMargin") + ": " + top[7] + "\n";
    if (top[8]) {
      summary += "- " + uiTextValue("explainFlightSpeed") + ": " + top[8] + "\n";
    }
    summary += uiTextValue("explainSource") + "\n";
    summary += uiTextValue("explainDirections") + "\n";
    summary += "- " + uiTextValue("explainSafety") + "\n";
    summary += "- " + uiTextValue("explainEndurance") + "\n";
    summary += "- " + uiTextValue("explainPayload") + "\n";
    summary += "- " + uiTextValue("explainSpeed") + "\n";
    summary += "- " + uiTextValue("explainFew");
    return summary;
  }

  function explainCurrentResults() {
    addI18nMessage("assistant", "explainCurrentResults");
  }

  function normalizeAiParams(requirements, fallback) {
    var params = jQuery.extend({}, fallback || getPageParams());
    if (!requirements) {
      return params;
    }
    delete params.total_weight_min;
    delete params.total_weight_max;
    delete params.reasoning_brief;
    delete params.flight_distance_km;
    delete params.flight_distance_kind;
    delete params.flight_height_m;

    if (requirements.copter_type && copterNames[requirements.copter_type]) {
      params.copter_type = requirements.copter_type;
    }
    if (requirements.weight_sign !== null && typeof requirements.weight_sign !== "undefined") {
      params.weight_sign = intOrDefault(requirements.weight_sign, params.weight_sign);
    }
    if (requirements.total_weight !== null && typeof requirements.total_weight !== "undefined") {
      var totalWeight = numberOrDefault(requirements.total_weight, params.total_weight);
      if (totalWeight > 0) {
        params.total_weight = totalWeight;
      }
    }
    if (requirements.hover_time !== null && typeof requirements.hover_time !== "undefined") {
      var hoverTime = numberOrDefault(requirements.hover_time, params.hover_time);
      if (hoverTime > 0) {
        params.hover_time = hoverTime;
      }
    }
    if (requirements.altitude !== null && typeof requirements.altitude !== "undefined") {
      params.altitude = numberOrDefault(requirements.altitude, params.altitude);
    }
    if ((requirements.aero_shape !== null && typeof requirements.aero_shape !== "undefined") || (requirements.aero_coef !== null && typeof requirements.aero_coef !== "undefined")) {
      var requestedShape = requirements.aero_shape !== null && typeof requirements.aero_shape !== "undefined"
        ? normalizeAeroShape(requirements.aero_shape)
        : "custom";
      params.aero_shape = requestedShape;
      params.aero_coef = normalizedAeroCoef(requestedShape, requirements.aero_coef);
    }
    if (requirements.design_purpose !== null && typeof requirements.design_purpose !== "undefined") {
      params.design_purpose = intOrDefault(requirements.design_purpose, params.design_purpose);
    }
    if (requirements.battery_type !== null && typeof requirements.battery_type !== "undefined") {
      params.battery_type = normalizeBatteryTypeKey(requirements.battery_type);
    }
    if (requirements.data_source !== null && typeof requirements.data_source !== "undefined") {
      params.data_source = intOrDefault(requirements.data_source, params.data_source);
    }
    if (requirements.preference_levels && typeof requirements.preference_levels === "object") {
      params.preference_levels = requirements.preference_levels;
    }
    var weightMin = numberOrDefault(requirements.total_weight_min, null);
    var weightMax = numberOrDefault(requirements.total_weight_max, null);
    if (weightMin === null) {
      weightMin = numberOrDefault(requirements.weight_range_min, null);
    }
    if (weightMax === null) {
      weightMax = numberOrDefault(requirements.weight_range_max, null);
    }
    if (weightMin !== null && weightMax !== null && weightMin > 0 && weightMax >= weightMin) {
      params.total_weight_min = weightMin;
      params.total_weight_max = weightMax;
    }
    if (requirements.reasoning_brief) {
      params.reasoning_brief = String(requirements.reasoning_brief).substring(0, 160);
    }
    ["flight_distance_km", "flight_height_m"].forEach(function (key) {
      var value = Number(requirements[key]);
      var maximum = key === "flight_distance_km" ? 100000 : 10000;
      if (value !== null && isFinite(value) && value > 0 && value <= maximum) {
        params[key] = value;
      }
    });
    if (params.flight_distance_km) {
      var kind = String(requirements.flight_distance_kind || "unspecified");
      params.flight_distance_kind = ["one_way", "round_trip", "total"].indexOf(kind) >= 0 ? kind : "unspecified";
    }

    return params;
  }

  function formatRetryDuration(totalSeconds) {
    var seconds = Math.max(1, Math.ceil(Number(totalSeconds) || 0));
    var hours = Math.floor(seconds / 3600);
    var minutes = Math.ceil((seconds % 3600) / 60);
    if (minutes >= 60) {
      hours += 1;
      minutes = 0;
    }
    if (hours > 0) {
      return String(hours) + uiTextValue("aiRateLimitHour")
        + (minutes > 0 ? String(minutes) + uiTextValue("aiRateLimitMinute") : "");
    }
    if (minutes > 0) {
      return String(minutes) + uiTextValue("aiRateLimitMinute");
    }
    return uiTextValue("aiRateLimitLessMinute");
  }

  function formatRecoveryTime(totalSeconds) {
    var date = new Date(new Date().getTime() + Math.max(1, Number(totalSeconds) || 0) * 1000);
    function pad(value) {
      return value < 10 ? "0" + value : String(value);
    }
    return pad(date.getMonth() + 1) + "-" + pad(date.getDate())
      + " " + pad(date.getHours()) + ":" + pad(date.getMinutes());
  }

  function aiHttpError(response, data) {
    var code = data && data.error ? String(data.error) : "";
    var error;
    if (response.status === 429 || code === "rate_limit_exceeded") {
      var headerSeconds = response.headers && response.headers.get
        ? response.headers.get("Retry-After")
        : "";
      var retrySeconds = Number(data && data.retry_after_seconds ? data.retry_after_seconds : headerSeconds) || 1;
      var requestLimit = Number(data && data.limit ? data.limit : 30) || 30;
      var windowHours = Number(data && data.window_seconds ? data.window_seconds : 18000) / 3600;
      error = new Error(uiTextValue("aiRateLimitMessage")
        .replace("{limit}", String(requestLimit))
        .replace("{windowHours}", String(Math.round(windowHours * 10) / 10))
        .replace("{duration}", formatRetryDuration(retrySeconds))
        .replace("{time}", formatRecoveryTime(retrySeconds)));
      error.code = "rate_limit_exceeded";
      error.retryAfterSeconds = retrySeconds;
      return error;
    }
    if (response.status === 403 && code === "ip_blocked") {
      var blockedUntil = data && data.blocked_until ? String(data.blocked_until) : "";
      error = new Error(blockedUntil
        ? uiTextValue("aiIpBlockedUntil").replace("{time}", blockedUntil)
        : uiTextValue("aiIpBlocked"));
      error.code = "ip_blocked";
      return error;
    }
    error = new Error(code || (uiTextValue("aiStatusPrefix") + response.status));
    error.code = code || "http_" + response.status;
    return error;
  }

  function callAiParse(text) {
    if (!window.fetch) {
      return Promise.reject(new Error(uiTextValue("fetchUnsupported")));
    }

    var requestOptions = {
      method: "POST",
      mode: "cors",
      headers: {
        "Content-Type": "application/json",
        "X-Requested-With": "XMLHttpRequest"
      },
      body: JSON.stringify({
        message: text,
        current_requirements: state.params || getPageParams()
      })
    };
    var abortTimer = null;
    if (window.AbortController) {
      var controller = new AbortController();
      requestOptions.signal = controller.signal;
      abortTimer = window.setTimeout(function () {
        controller.abort();
      }, 30000);
    }

    return fetch("php/SelectionV2AiParse.php", requestOptions).then(function (response) {
      if (abortTimer) {
        window.clearTimeout(abortTimer);
      }
      return response.text().then(function (raw) {
        var data = null;
        try {
          data = raw ? JSON.parse(raw) : null;
        } catch (ignore) {
          data = null;
        }
        if (!response.ok) {
          throw aiHttpError(response, data);
        }
        if (!data) {
          throw new Error(uiTextValue("aiNoParams"));
        }
        return data;
      });
    }).then(function (data) {
      if (!data.success || !data.requirements) {
        throw new Error(data.error || uiTextValue("aiNoParams"));
      }
      var completion = inferCompletionParams(text);
      var params = normalizeAiParams(data.requirements, completion.params);
      jQuery.extend(params, parseMissionDetails(effectiveRequirementText(text)));
      params.__parse_source = data.source || "deepseek";
      params.__parse_warning = data.warning || "";
      params.__options = normalizeParameterOptions(data.options, params);
      return params;
    }).catch(function (error) {
      if (abortTimer) {
        window.clearTimeout(abortTimer);
      }
      if (error && error.name === "AbortError") {
        throw new Error(uiTextValue("aiTimeout"));
      }
      throw error;
    });
  }

  function comparisonPreferenceJson(params) {
    var levelValues = { off: 0, low: 0.25, medium: 0.5, high: 0.75, priority: 1 };
    var levels = resolvedPreferenceLevels(params);
    var weights = {};
    var keys = preferenceDefs().map(function (def) { return def.key; });
    for (var i = 0; i < keys.length; i++) {
      var level = String(levels[keys[i]] || "medium").toLowerCase();
      weights[keys[i]] = typeof levelValues[level] === "number" ? levelValues[level] : 0.5;
    }
    return JSON.stringify({ version: "1.0", source: "smart_suggest", weights: weights,
      ranking: params.option_id === "value" || params.option_id === "capacity" ? "min_motor_price" : "weighted" });
  }

  function comparisonSelectionKey(params) {
    return [
      params.copter_type,
      intOrDefault(params.weight_sign, 0),
      clampNumber(params.total_weight, 1.2, 0.5, 150),
      clampNumber(params.hover_time, 17, 0.1, 200),
      clampNumber(params.altitude, 50, -1500, 10000),
      intOrDefault(params.design_purpose, 0),
      batteryTypeId(params.battery_type),
      intOrDefault(params.data_source, 9),
      0,
      normalizeAeroShape(params.aero_shape),
      normalizedAeroCoef(params.aero_shape, params.aero_coef)
    ].join(",");
  }

  function requestComparisonSolution(params) {
    var url = "php/ReCalcReq_v2.php?format=json&key="
      + encodeURIComponent(comparisonSelectionKey(params))
      + "&pref=" + encodeURIComponent(comparisonPreferenceJson(params));
    function attempt(retried) {
      var controller = window.AbortController ? new window.AbortController() : null;
      var timer = controller ? window.setTimeout(function () { controller.abort(); }, 120000) : null;
      var options = {
        method: "GET", credentials: "same-origin", cache: "no-store",
        headers: { "X-Requested-With": "XMLHttpRequest" }
      };
      if (controller) { options.signal = controller.signal; }
      function clearTimer() { if (timer) { window.clearTimeout(timer); } }
      return window.fetch(url, options).then(function (response) {
        if (!response.ok) {
          var error = new Error("Selection V2 HTTP " + response.status);
          error.retryable = response.status >= 500;
          throw error;
        }
        return response.json();
      }).then(function (data) {
        clearTimer();
        if (data && (data.error === "no_priced_feasible_candidate" || data.error === "12")) {
          return data;
        }
        if (!data || !data.success || !data.candidates || !data.candidates.length) {
          throw new Error(data && data.error ? data.error : "no_selection_result");
        }
        return data;
      }).catch(function (error) {
        clearTimer();
        var networkFailure = error && (error.name === "TypeError" || error.name === "AbortError");
        if (!retried && (networkFailure || error.retryable)) {
          return new Promise(function (resolve) { window.setTimeout(resolve, 800); }).then(function () {
            return attempt(true);
          });
        }
        if (networkFailure) {
          throw new Error(currentLang() === "en"
            ? "Cannot reach the local selection service after retrying. Reopen the desktop app and try again."
            : "重试后仍无法连接本地选型服务，请重新打开桌面程序后再试。任务参数已保留。");
        }
        throw error;
      });
    }
    return attempt(false);
  }

  function comparisonAircraftPriceAvailable(candidate) {
    var price = Number(candidate && candidate.aircraft && candidate.aircraft.estimated_price_cny);
    return isFinite(price) && price > 0;
  }

  function comparisonAircraftPriceLabel(candidate, text) {
    return comparisonAircraftPriceAvailable(candidate)
      ? text.setPrice + " ≈" + formatUavPriceCny(candidate.aircraft.estimated_price_cny)
      : text.priceUnknown;
  }

  function comparisonAircraftPriceTitle(candidate, text) {
    var parts = candidate && candidate.aircraft && candidate.aircraft.price_breakdown;
    if (!parts) { return text.priceEstimateNote + uavPriceConversionNote(); }
    return text.priceEstimateNote + " (" + formatUavPriceCny(parts.motor_set_cny)
      + " + " + formatUavPriceCny(parts.esc_set_cny)
      + " + " + formatUavPriceCny(parts.propeller_set_cny)
      + " + " + formatUavPriceCny(parts.battery_cny)
      + ") × " + Number(parts.size_factor).toFixed(2) + uavPriceConversionNote();
  }

  function comparisonComponentPriceTitle(candidate, key, kindKey, count, text, compact) {
    var parts = candidate && candidate.aircraft && candidate.aircraft.price_breakdown;
    var unitPrice = parts && count > 0 ? Number(parts[key]) / count : 0;
    var kind = parts && parts[kindKey];
    var label = kind === "observed" ? (compact ? text.observedShort : text.componentObservedPrice)
      : kind === "official" ? (compact ? text.officialShort : text.componentOfficialPrice)
      : kind === "predicted" ? (compact ? text.predictedShort : text.componentPredictedPrice)
      : text.componentUnitPrice;
    return isFinite(unitPrice) && unitPrice > 0
      ? label + (kind === "observed" || kind === "official" ? " " : " ≈")
        + formatUavPriceCny(unitPrice) + (compact ? "" : uavPriceConversionNote()) : "";
  }

  function chooseDistinctComparisonCandidates(responses, profiles) {
    var used = {};
    var selected = [];
    for (var i = 0; i < responses.length; i++) {
      var candidates = (responses[i].candidates || []).slice(0);
      if (profiles[i] && profiles[i].option_id === "endurance") {
        candidates.sort(function (a, b) {
          return Number(b.aircraft && b.aircraft.hover_time_min || 0)
            - Number(a.aircraft && a.aircraft.hover_time_min || 0);
        });
      }
      var chosen = null;
      // The cheapest feasible choice may also be the balanced choice.
      var minimumPrice = profiles[i] && (profiles[i].option_id === "value" || profiles[i].option_id === "capacity");
      if (minimumPrice) {
        // All profiles share the mission. Include their feasible configurations so
        // a cheaper balanced/endurance result can also be the best-value result.
        candidates = [];
        for (var responseIndex = 0; responseIndex < responses.length; responseIndex++) {
          candidates = candidates.concat(responses[responseIndex].candidates || []);
        }
        candidates = candidates.filter(function (candidate) {
          return candidate.full_match === true
            && (!candidate.motor || candidate.motor.sale_status !== "delisted")
            && comparisonAircraftPriceAvailable(candidate);
        });
        candidates.sort(function (a, b) { return Number(a.aircraft.estimated_price_cny) - Number(b.aircraft.estimated_price_cny); });
      }
      for (var j = 0; j < candidates.length; j++) {
        if (minimumPrice || !used[candidates[j].uid]) {
          chosen = candidates[j];
          break;
        }
      }
      if (!chosen && candidates.length) {
        chosen = candidates[0];
      }
      if (chosen) {
        used[chosen.uid] = true;
      }
      selected.push({ profile: profiles[i], candidate: chosen, error: minimumPrice ? (chosen ? "" : "no_priced_feasible_candidate") : (responses[i].error || "") });
    }
    return selected;
  }

  function comparisonMotorCount(copterType) {
    var parts = String(copterType || "4:1").split(":");
    return Math.max(1, intOrDefault(parts[0], 4) * intOrDefault(parts[1], 1));
  }

  function comparisonFrameCode(copterType) {
    var map = { "3:1": "TRI", "4:1": "QUAD", "6:1": "HEXA", "8:1": "OCTO", "3:2": "Y6A", "4:2": "OCTO_QUAD" };
    return map[copterType] || "QUAD";
  }

  function comparisonEvaluationUrl(candidate, params) {
    var motor = candidate.motor || {};
    var prop = candidate.propeller || {};
    var battery = candidate.battery || {};
    var aircraft = candidate.aircraft || {};
    var altitude = Number(params.altitude) || 0;
    var query = {
      ef: "1",
      brand: motor.brand || "",
      model: motor.model || "",
      voltage: battery.cells || motor.voltage_s || "",
      prop: prop.model || "",
      cap: battery.capacity_mah || "",
      battype: battery.type || params.battery_type || "lipo",
      db: params.data_source || 9,
      frame: comparisonFrameCode(params.copter_type),
      wmode: "0",
      weight: aircraft.total_weight_kg || params.total_weight,
      framesize: aircraft.frame_mm || "",
      alt: altitude,
      temp: Math.round((25 - 6 * altitude / 1000) * 10) / 10,
      aero: normalizeAeroShape(params.aero_shape),
      aerocoef: normalizedAeroCoef(params.aero_shape, params.aero_coef),
      _ts: new Date().getTime()
    };
    var parts = [];
    for (var key in query) {
      if (query.hasOwnProperty(key)) {
        parts.push(encodeURIComponent(key) + "=" + encodeURIComponent(query[key]));
      }
    }
    return "index.html?" + parts.join("&");
  }

  function comparisonSpec(label, value, title) {
    return '<div class="uav-ai-spec"><span>' + escapeHtml(label) + '</span><b'
      + (title ? ' title="' + escapeHtml(title).replace(/"/g, "&quot;") + '"' : '')
      + '>' + escapeHtml(value) + '</b></div>';
  }

  function comparisonMetric(label, value) {
    return '<div class="uav-ai-metric"><span>' + escapeHtml(label) + '</span><b>' + escapeHtml(value) + '</b></div>';
  }

  function safeExternalUrl(value) {
    var url = String(value || "").trim();
    return /^https?:\/\//i.test(url) ? url : "";
  }

  function motorOfficialSearchUrl(motor) {
    motor = motor || {};
    var brand = String(motor.brand || "").trim();
    var model = String(motor.model || "").trim();
    var query = [brand, model, currentLang() === "en" ? "official website" : "官网 官方网站"]
      .filter(function (part) { return !!part; })
      .join(" ");
    return "https://www.bing.com/search?q=" + encodeURIComponent(query);
  }

  function loadSelectionHistory() {
    if (!window.localStorage) {
      return [];
    }
    try {
      var parsed = JSON.parse(window.localStorage.getItem(selectionHistoryKey) || "[]");
      return Array.isArray(parsed) ? parsed.slice(0, selectionHistoryLimit) : [];
    } catch (e) {
      return [];
    }
  }

  function storeSelectionHistory(records) {
    if (!window.localStorage) {
      return;
    }
    try {
      window.localStorage.setItem(selectionHistoryKey, JSON.stringify(records.slice(0, selectionHistoryLimit)));
    } catch (e) {}
  }

  function saveSelectionHistory(prompt, params, items) {
    if (!items || !items.length) {
      return;
    }
    var validItems = items.filter(function (item) { return item && item.candidate; });
    if (!validItems.length) {
      return;
    }
    var record;
    try {
      record = JSON.parse(JSON.stringify({
        id: "selection-" + (new Date().getTime()) + "-" + Math.floor(Math.random() * 1000000),
        created_at: new Date().toISOString(),
        prompt: String(prompt || ""),
        params: params || {},
        items: validItems
      }));
    } catch (e) {
      return;
    }
    var records = loadSelectionHistory();
    records.unshift(record);
    storeSelectionHistory(records);
  }

  function formatHistoryDate(value) {
    var date = new Date(value);
    if (isNaN(date.getTime())) {
      return "";
    }
    try {
      return date.toLocaleString(currentLang() === "en" ? "en-US" : "zh-CN", {
        year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit"
      });
    } catch (e) {
      return date.toLocaleString();
    }
  }

  function historyMissionSummary(params) {
    params = params || {};
    var copter = copterNames[params.copter_type] || params.copter_type || "-";
    var weightLabel = weightValueLabels[intOrDefault(params.weight_sign, 0)] || labels.total_weight;
    var weight = formatCompactNumber(numberOrDefault(params.total_weight, 0)) + " kg";
    var hover = formatCompactNumber(numberOrDefault(params.hover_time, 0)) + " min";
    var altitude = formatCompactNumber(numberOrDefault(params.altitude, 0)) + " m";
    return copter + " · " + weightLabel + " " + weight + " · " + hover + " · " + altitude;
  }

  function renderSelectionHistory() {
    var records = loadSelectionHistory();
    var text = comparisonText();
    var html = "";
    if (!records.length) {
      html = '<div class="uav-history-empty">' + escapeHtml(uiTextValue("historyEmpty")) + '</div>';
    }
    for (var i = 0; i < records.length; i++) {
      var record = records[i] || {};
      var items = Array.isArray(record.items) ? record.items : [];
      html += '<article class="uav-history-record">';
      html += '<div class="uav-history-record-head"><time>' + escapeHtml(formatHistoryDate(record.created_at)) + '</time>';
      html += '<button type="button" class="uav-history-delete" data-history-id="' + escapeHtml(record.id || "") + '" title="' + escapeHtml(uiTextValue("historyDelete")) + '" aria-label="' + escapeHtml(uiTextValue("historyDelete")) + '">&times;</button></div>';
      if (record.prompt) {
        html += '<div class="uav-history-prompt"><span>' + escapeHtml(uiTextValue("historyScenario")) + '</span><strong>' + escapeHtml(record.prompt) + '</strong></div>';
      }
      html += '<div class="uav-history-mission">' + escapeHtml(historyMissionSummary(record.params)) + '</div>';
      html += '<div class="uav-history-solutions">';
      for (var j = 0; j < items.length; j++) {
        var item = items[j] || {};
        var candidate = item.candidate || {};
        var motor = candidate.motor || {};
        var battery = candidate.battery || {};
        var optionId = item.profile && item.profile.option_id ? item.profile.option_id : (j === 1 ? "endurance" : (j === 2 ? "value" : "balanced"));
        var price = comparisonAircraftPriceLabel(candidate, text);
        html += '<div class="uav-history-solution"><span class="is-' + escapeHtml(optionId) + '">' + escapeHtml(optionText(optionId, "")) + '</span>';
        html += '<strong>' + escapeHtml((motor.brand || "") + " " + (motor.model || "")) + '</strong>';
        html += '<small>' + escapeHtml((battery.label || "-") + " · " + price) + '</small></div>';
      }
      html += '</div><button type="button" class="uav-history-view" data-history-id="' + escapeHtml(record.id || "") + '">' + escapeHtml(uiTextValue("historyView")) + '</button>';
      html += '</article>';
    }
    jQuery(".uav-assistant-history-list").html(html);
    jQuery(".uav-assistant-history-count").text(records.length);
  }

  function setSelectionHistoryOpen(open) {
    var isOpen = !!open;
    if (isOpen) {
      renderSelectionHistory();
    }
    jQuery(".uav-assistant-history").toggleClass("is-open", isOpen).attr("aria-hidden", isOpen ? "false" : "true");
    jQuery(".uav-assistant-history-toggle").attr("aria-expanded", isOpen ? "true" : "false");
  }

  function showSelectionHistoryRecord(id) {
    var records = loadSelectionHistory();
    var record = null;
    for (var i = 0; i < records.length; i++) {
      if (records[i] && records[i].id === id) {
        record = records[i];
        break;
      }
    }
    if (!record) {
      return;
    }
    var items = Array.isArray(record.items) ? record.items : [];
    state.params = record.params || state.params;
    state.solutionProfiles = items.map(function (item) { return item.profile || {}; });
    state.activePrompt = String(record.prompt || "");
    renderParams();
    setSelectionHistoryOpen(false);
    jQuery(".uav-assistant-messages").empty();
    if (record.prompt) {
      addMessage("user", record.prompt);
    }
    addMissionSummary(state.params, state.activePrompt);
    addComparisonSolutionCards(items);
    jQuery(".uav-assistant-feedback").hide();
  }

  function missionSummaryHtml(params, prompt, inactive) {
    var en = currentLang() === "en";
    var raw = effectiveRequirementText(prompt || "");
    var explicit = detectExplicitRequirementFields(raw);
    var supplied = parseMissionDetails(raw);
    var parsed = parseRequirement(raw);
    var ai = !!params.__parse_source && params.__parse_source !== "local_rule";
    var unknown = en ? "Not provided" : "未提供";
    var inferred = en ? (ai ? "AI estimate" : "Rule default") : (ai ? "AI 补充估计" : "规则补充");
    function origin(given, value) {
      if (!value) { return en ? "Needs input" : "待补充"; }
      return given ? (en ? "User input" : "用户输入")
        : (explicit.keep_current ? (en ? "Current settings" : "沿用当前") : inferred);
    }
    function same(key) { return sameNumberValue(params[key], parsed[key]); }
    var kinds = en ? { one_way: "One-way", round_trip: "Round-trip total", total: "Total route", unspecified: "Scope unspecified" }
      : { one_way: "单程", round_trip: "往返总距离", total: "总航程", unspecified: "距离口径未说明" };
    var distance = params.flight_distance_km;
    var hasHeight = typeof params.flight_height_m === "number" && isFinite(params.flight_height_m);
    var weight = formatParamValue("total_weight", params.total_weight);
    if (params.total_weight_min && params.total_weight_max > params.total_weight_min) {
      weight += " (" + formatCompactNumber(params.total_weight_min) + "–" + formatCompactNumber(params.total_weight_max) + " kg)";
    }
    var fields = [
      [weightValueLabels[params.weight_sign] || labels.total_weight, weight,
        /\d+(?:\.\d+)?\s*(kg|公斤|千克|g|克)(?![a-z])/i.test(raw) && same("total_weight"), true, "total_weight"],
      [en ? "Mission distance target" : "任务飞行距离", distance ? String(Math.round(distance * 1000) / 1000) + " km · " + (kinds[params.flight_distance_kind] || kinds.unspecified) : unknown,
        typeof supplied.flight_distance_km === "number" && sameNumberValue(distance, supplied.flight_distance_km), !!distance, "flight_distance_km"],
      [en ? "Target hover endurance" : "目标悬停续航", formatParamValue("hover_time", params.hover_time),
        /\d+(?:\.\d+)?\s*(分钟|min|mins|minute|minutes)/i.test(raw) && same("hover_time"), true, "hover_time"],
      [en ? "Flight height above ground" : "离地飞行高度", hasHeight ? formatCompactNumber(params.flight_height_m) + " m" : unknown,
        typeof supplied.flight_height_m === "number" && sameNumberValue(params.flight_height_m, supplied.flight_height_m), hasHeight, "flight_height_m"],
      [en ? "Takeoff-site altitude" : "起飞地海拔", formatParamValue("altitude", params.altitude),
        /(?:海拔|altitude)[^\d-]{0,12}-?\d/i.test(raw) && same("altitude"), true, "altitude"],
      [labels.copter_type, formatParamValue("copter_type", params.copter_type), explicit.copter_type && params.copter_type === parsed.copter_type, true, "copter_type"],
      [labels.design_purpose, formatParamValue("design_purpose", params.design_purpose), explicit.purpose && same("design_purpose"), true, "design_purpose"],
      [labels.battery_type, formatParamValue("battery_type", params.battery_type), explicit.battery_type && params.battery_type === parsed.battery_type, true, "battery_type"]
    ];
    var html = '<section class="uav-mission-summary"><div class="uav-mission-heading"><strong>'
      + (en ? "Mission parameters" : "任务参数解读") + '</strong><span>'
      + (en ? (ai ? "Parsed by AI" : "Parsed by local rules") : (ai ? "AI 解析结果" : "本地规则解析结果")) + '</span></div>';
    html += '<div class="uav-mission-grid">';
    fields.forEach(function (field) {
      var modified = params.__user_modified && params.__user_modified[field[4]];
      html += '<div class="uav-mission-field"><span>' + escapeHtml(field[0]) + '</span><strong>'
        + escapeHtml(field[1]) + '</strong><small class="' + (modified || field[2] ? 'is-supplied' : 'is-assumed') + '">'
        + escapeHtml(modified ? (en ? "Edited by user" : "用户修改") : origin(field[2], field[3])) + '</small></div>';
    });
    html += '</div>';
    var rationale = params.reasoning_brief || (en
      ? "Explicit requirements are retained; unspecified fields use mission estimates or current defaults."
      : "保留明确提供的任务要求，缺省字段采用任务场景估计或当前默认值。建议核对补充估计后再进行飞行评估。");
    html += '<p class="uav-mission-rationale">' + escapeHtml((params.__user_modified
      ? (en ? "Original interpretation: " : "原始解析依据：") : (en ? "Selection basis: " : "参数选取依据：")) + rationale) + '</p>';
    if (params.__user_modified) {
      html += '<p class="uav-mission-rationale">' + (en ? "Edited values above take precedence for selection." : "选型以卡片中用户修改后的参数为准。") + '</p>';
    }
    html += '<p class="uav-mission-note">' + (en
      ? "Distance is a mission target; it is not yet used as a range constraint in ranking. Actual range needs flight evaluation. Altitude and flight height are separate. Send revised values to adjust the mission."
      : "飞行距离是任务目标，当前尚未作为航程约束参与排序，实际可飞距离需进入飞行评估确认。海拔与离地高度分别记录。") + '</p>';
    var disabled = inactive ? ' disabled' : '';
    html += '<div class="uav-mission-actions"><button type="button" class="uav-mission-edit"' + disabled + '>'
      + (en ? "Edit parameters" : "修改参数") + '</button><button type="button" class="uav-mission-confirm"' + disabled + '>'
      + (params.__mission_confirmed ? (en ? "Recalculate" : "重新选型") : (en ? "Confirm and select" : "确认并选型")) + '</button></div>';
    html += '<div class="uav-mission-editor" hidden></div></section>';
    return html;
  }

  function addMissionSummary(params, prompt) {
    jQuery(".uav-mission-message").data("missionInactive", true).find("button").prop("disabled", true);
    var $message = jQuery('<div class="uav-assistant-message assistant uav-mission-message"></div>');
    $message.data("missionParams", cloneParams(params)).data("missionPrompt", String(prompt || ""));
    $message.html(missionSummaryHtml(params, prompt));
    jQuery(".uav-assistant-messages").append($message);
    return $message;
  }

  function prepareMissionConfirmation(params, prompt) {
    delete params.__mission_confirmed;
    state.params = params;
    renderParams();
    resetFeedbackState();
    jQuery(".uav-assistant-feedback").hide();
    var $message = addMissionSummary(params, prompt);
    showSolutionMessageFromTop($message.get(0));
    setStatus(currentLang() === "en" ? "Review the mission parameters, then confirm to calculate." : "请核对任务参数，可修改后点击“确认并选型”。");
    jQuery(".uav-assistant-results-state").text(uiTextValue("resultsAwaitingConfirmation"));
    state.isParsing = false;
  }

  function missionEditorHtml(params) {
    var en = currentLang() === "en";
    function numeric(key, label, min, max, optional) {
      var value = typeof params[key] === "number" && isFinite(params[key]) ? params[key] : "";
      return '<label><span>' + escapeHtml(label) + '</span><input type="number" name="' + key + '" min="' + min + '" max="' + max
        + '" step="any" value="' + value + '"' + (optional ? '' : ' required') + '></label>';
    }
    function select(key, label, options) {
      var html = '<label><span>' + escapeHtml(label) + '</span><select name="' + key + '">';
      Object.keys(options).forEach(function (value) {
        html += '<option value="' + value + '"' + (String(params[key]) === value ? ' selected' : '') + '>' + escapeHtml(options[value]) + '</option>';
      });
      return html + '</select></label>';
    }
    var kinds = en ? { unspecified: "Unspecified", one_way: "One-way", round_trip: "Round-trip total", total: "Total route" }
      : { unspecified: "口径未说明", one_way: "单程", round_trip: "往返总距离", total: "总航程" };
    var html = '<form class="uav-mission-edit-form"><div class="uav-mission-edit-grid">';
    html += select("weight_sign", en ? "Weight type" : "重量类型", weightSignNames);
    html += numeric("total_weight", en ? "Weight (kg)" : "重量 (kg)", 0.5, 150, false);
    html += numeric("flight_distance_km", en ? "Mission distance (km, optional)" : "任务飞行距离 (km，可留空)", 0.001, 100000, true);
    html += select("flight_distance_kind", en ? "Distance scope" : "距离口径", kinds);
    html += numeric("hover_time", en ? "Hover endurance (min)" : "目标悬停续航 (分钟)", 0.1, 200, false);
    html += numeric("flight_height_m", en ? "Flight height (m, optional)" : "离地飞行高度 (m，可留空)", 0, 10000, true);
    html += numeric("altitude", en ? "Site altitude (m)" : "起飞地海拔 (m)", -1500, 10000, false);
    html += select("copter_type", labels.copter_type, copterNames);
    html += select("design_purpose", labels.design_purpose, purposeNames);
    html += select("battery_type", labels.battery_type, batteryTypeNames);
    html += '</div><p class="uav-mission-edit-error" role="alert"></p><div class="uav-mission-actions">';
    html += '<button type="button" class="uav-mission-edit-cancel">' + (en ? "Cancel" : "取消") + '</button>';
    html += '<button type="submit" class="uav-mission-edit-save">' + (en ? "Save parameters" : "保存修改") + '</button></div></form>';
    return html;
  }

  function saveMissionEdits($message) {
    var $form = $message.find(".uav-mission-edit-form");
    var params = cloneParams($message.data("missionParams"));
    var modified = cloneParams(params.__user_modified || {});
    var rules = { total_weight: [0.5, 150], hover_time: [0.1, 200], altitude: [-1500, 10000], flight_distance_km: [0.001, 100000], flight_height_m: [0, 10000] };
    var valid = true;
    Object.keys(rules).forEach(function (key) {
      var raw = jQuery.trim($form.find('[name="' + key + '"]').val());
      var optional = key === "flight_distance_km" || key === "flight_height_m";
      var value = raw === "" && optional ? undefined : Number(raw);
      if (!(raw === "" && optional) && (raw === "" || !isFinite(value) || value < rules[key][0] || value > rules[key][1])) { valid = false; }
      if (params[key] !== value) { modified[key] = true; }
      if (typeof value === "undefined") { delete params[key]; } else { params[key] = value; }
    });
    var allowed = { weight_sign: weightSignNames, copter_type: copterNames, design_purpose: purposeNames, battery_type: batteryTypeNames,
      flight_distance_kind: { unspecified: true, one_way: true, round_trip: true, total: true } };
    Object.keys(allowed).forEach(function (key) {
      var value = $form.find('[name="' + key + '"]').val();
      if (!Object.prototype.hasOwnProperty.call(allowed[key], value)) { valid = false; }
      if (String(params[key]) !== value) { modified[key] = true; }
      params[key] = key === "weight_sign" || key === "design_purpose" ? Number(value) : value;
    });
    if (!valid) {
      $form.find(".uav-mission-edit-error").text(currentLang() === "en" ? "Enter valid values within the allowed ranges." : "请输入有效数值，并检查各参数的允许范围。");
      return;
    }
    if (modified.weight_sign || modified.total_weight) {
      delete params.total_weight_min;
      delete params.total_weight_max;
      modified.total_weight = true;
    }
    if (modified.flight_distance_kind) { modified.flight_distance_km = true; }
    if (Object.keys(modified).length) { params.__user_modified = modified; }
    delete params.__mission_confirmed;
    if (!params.flight_distance_km) { delete params.flight_distance_kind; }
    $message.data("missionParams", params).html(missionSummaryHtml(params, $message.data("missionPrompt")));
    $message.nextUntil(".uav-mission-message", ".uav-ai-solutions-message").remove();
    state.solutionItems = [];
    state.solutionProfiles = [];
    resetFeedbackState();
    jQuery(".uav-assistant-feedback").hide();
    jQuery(".uav-assistant-results-state").text(uiTextValue("resultsAwaitingConfirmation"));
    state.params = params;
    renderParams();
    setStatus(currentLang() === "en" ? "Changes saved. Confirm to calculate the solutions." : "修改已保存，请点击“确认并选型”生成方案。");
  }

  function comparisonText() {
    if (currentLang() === "en") {
      return {
        heading: "Three recommended solutions", note: "Different objectives, same mission constraints",
        motor: "Motor and ESC", battery: "Battery and propeller", priceUnknown: "No current price", priceDelisted: "Delisted",
        kv: "Motor KV", cells: "Motor voltage", maxCurrent: "Max current", maxThrust: "Single max thrust",
        unitMass: "Unit powertrain mass", esc: "ESC", motorUnitPrice: "Motor unit price", escUnitPrice: "ESC unit price",
        batteryModel: "Battery pack", capacity: "Capacity", voltage: "Nominal voltage",
        cRate: "Selected C", energy: "Energy", batteryMass: "Battery mass", prop: "Propeller",
        hover: "Hover", hoverThrottle: "Hover throttle", payload: "Payload margin", speed: "Max speed", frame: "Frame",
        evaluate: "Open flight evaluation", manual: "Adjust manually", source: "Product / price source",
        officialSearch: "Search brand website", noResult: "No valid solution",
        setPrice: "Aircraft", motors: "motors", pricePredicted: "Predicted price", componentUnitPrice: "Unit price",
        componentObservedPrice: "Listed unit price", componentOfficialPrice: "Official unit price", componentPredictedPrice: "Predicted unit price",
        observedShort: "Listed", officialShort: "Official", predictedShort: "Est.",
        priceEstimateNote: "((Motor + ESC + propeller) × rotor count + battery) × frame-size factor. Shipping and tax excluded."
      };
    }
    return {
      heading: "三种推荐方案", note: "同一任务约束，不同优化目标",
      motor: "电机与电调", battery: "电池与螺旋桨", priceUnknown: "暂无售价", priceDelisted: "已下架",
      kv: "电机 KV", cells: "适配电压", maxCurrent: "最大电流", maxThrust: "单电机最大推力",
      unitMass: "单套动力质量", esc: "电调型号", motorUnitPrice: "电机单价", escUnitPrice: "电调单价",
      batteryModel: "电池型号", capacity: "电池容量", voltage: "标称电压",
      cRate: "选用 C 倍率", energy: "电池能量", batteryMass: "估算电池质量", prop: "螺旋桨型号",
      hover: "悬停时间", hoverThrottle: "悬停油门", payload: "载荷余量", speed: "最大速度", frame: "建议轴距",
      evaluate: "进入飞行评估", manual: "自助调整", source: "产品/价格来源",
      officialSearch: "搜索品牌官网", noResult: "没有可用方案",
      setPrice: "整机", motors: "个电机", pricePredicted: "预测价格", componentUnitPrice: "单件价格",
      componentObservedPrice: "单件售价", componentOfficialPrice: "官网单件价", componentPredictedPrice: "单件预测价",
      observedShort: "售价", officialShort: "官网价", predictedShort: "预测",
      priceEstimateNote: "((电机＋电调＋旋桨) × 旋翼数＋电池) × 轴距系数；不含运费和税费。"
    };
  }

  function addComparisonSolutionCards(items, $existingMessage) {
    var text = comparisonText();
    if (!$existingMessage) { state.solutionItems = Array.isArray(items) ? items : []; }
    var resultCount = 0;
    var html = '<div class="uav-ai-solutions-heading"><strong>' + escapeHtml(text.heading) + '</strong><span>' + escapeHtml(text.note) + '</span></div>';
    html += '<div class="uav-ai-solutions">';
    for (var i = 0; i < items.length; i++) {
      var profile = items[i].profile;
      var candidate = items[i].candidate;
      var id = profile.option_id || (i === 1 ? "endurance" : (i === 2 ? "value" : "balanced"));
      if (candidate && (id === "value" || id === "capacity") && !comparisonAircraftPriceAvailable(candidate)) {
        candidate = null;
        if (!$existingMessage) { state.solutionItems[i] = { profile: profile, candidate: null, error: "no_priced_feasible_candidate" }; }
      }
      if (!candidate) {
        var emptyReason = items[i].error === "no_priced_feasible_candidate"
          ? (currentLang() === "en" ? "No priced design meets the mission." : "暂无满足任务要求且可估价的方案。") : text.noResult;
        html += '<div class="uav-ai-empty">' + escapeHtml(optionText(id, "")) + ': ' + escapeHtml(emptyReason) + '</div>';
        continue;
      }
      resultCount++;
      var motor = candidate.motor || {};
      var battery = candidate.battery || {};
      var prop = candidate.propeller || {};
      var aircraft = candidate.aircraft || {};
      var count = comparisonMotorCount(profile.copter_type);
      var price = comparisonAircraftPriceLabel(candidate, text);
      var motorPriceTitle = comparisonComponentPriceTitle(candidate, "motor_set_cny", "motor_price_kind", count, text);
      var escPriceTitle = comparisonComponentPriceTitle(candidate, "esc_set_cny", "esc_price_kind", count, text);
      var propPriceTitle = comparisonComponentPriceTitle(candidate, "propeller_set_cny", "propeller_price_kind", count, text);
      var batteryPriceTitle = comparisonComponentPriceTitle(candidate, "battery_cny", "battery_price_kind", 1, text);
      var evalUrl = comparisonEvaluationUrl(candidate, profile);
      var sourceUrl = safeExternalUrl(motor.price_source_url);
      var officialUrl = sourceUrl || motorOfficialSearchUrl(motor);
      var officialLabel = sourceUrl ? text.source : text.officialSearch;
      var savedContribution = items[i].contributionSaved;
      html += '<article class="uav-ai-solution is-' + escapeHtml(id) + '" data-solution-index="' + i + '">';
      html += '<div class="uav-ai-solution-head">';
      html += '<div class="uav-ai-solution-kicker"><strong>' + escapeHtml(optionText(id, "")) + '</strong><span class="uav-ai-price is-predicted" title="' + escapeHtml(comparisonAircraftPriceTitle(candidate, text)) + '">' + escapeHtml(price) + '</span></div>';
      html += '<h3 title="' + escapeHtml(motorPriceTitle).replace(/"/g, "&quot;") + '">' + escapeHtml((motor.brand || "") + " " + (motor.model || "")) + '</h3>';
      html += '<div class="uav-ai-solution-subtitle">' + count + ' ' + escapeHtml(text.motors) + ' · <span title="' + escapeHtml(escPriceTitle).replace(/"/g, "&quot;") + '">' + escapeHtml(candidate.esc.model || "-") + '</span> · <span title="' + escapeHtml(propPriceTitle).replace(/"/g, "&quot;") + '">' + escapeHtml(prop.model || "-") + '</span></div>';
      html += '</div>';
      html += '<div class="uav-ai-spec-section"><h4>' + escapeHtml(text.motor) + '</h4><div class="uav-ai-spec-grid">';
      html += comparisonSpec(text.motorUnitPrice,
        comparisonComponentPriceTitle(candidate, "motor_set_cny", "motor_price_kind", count, text, true) || text.priceUnknown,
        motorPriceTitle);
      html += comparisonSpec(text.escUnitPrice,
        comparisonComponentPriceTitle(candidate, "esc_set_cny", "esc_price_kind", count, text, true) || text.priceUnknown,
        escPriceTitle);
      html += comparisonSpec(text.kv, motor.kv + " KV");
      html += comparisonSpec(text.cells, motor.voltage_s + "S");
      html += comparisonSpec(text.maxCurrent, motor.max_current_a + " A");
      html += comparisonSpec(text.maxThrust, motor.single_max_thrust_kg + " kg");
      html += comparisonSpec(text.unitMass, motor.powertrain_unit_mass_kg + " kg");
      html += comparisonSpec(text.esc, candidate.esc.model || "-", escPriceTitle);
      html += '</div></div>';
      html += '<div class="uav-ai-spec-section"><h4>' + escapeHtml(text.battery) + '</h4><div class="uav-ai-spec-grid">';
      html += comparisonSpec(text.batteryModel, battery.label || "-", batteryPriceTitle);
      html += comparisonSpec(text.capacity, battery.capacity_mah + " mAh");
      html += comparisonSpec(text.voltage, battery.nominal_voltage_v + " V / " + battery.cells + "S");
      html += comparisonSpec(text.cRate, battery.selected_c + " C");
      html += comparisonSpec(text.energy, battery.energy_wh + " Wh");
      html += comparisonSpec(text.batteryMass, battery.estimated_mass_kg + " kg");
      html += comparisonSpec(text.prop, prop.model || "-", propPriceTitle);
      if (typeof aircraft.hover_throttle_pct === "number" && isFinite(aircraft.hover_throttle_pct)) {
        html += comparisonSpec(text.hoverThrottle, aircraft.hover_throttle_pct.toFixed(1) + "%");
      }
      html += '</div></div>';
      html += '<div class="uav-ai-metrics">';
      html += comparisonMetric(text.hover, aircraft.hover_time_min + " min");
      html += comparisonMetric(text.payload, aircraft.payload_margin_kg + " kg");
      html += comparisonMetric(text.speed, aircraft.max_forward_speed_m_s + " m/s");
      html += '</div>';
      html += '<div class="uav-ai-solution-actions">';
      html += '<a class="uav-ai-evaluate" href="' + escapeHtml(evalUrl) + '" target="_blank" rel="noopener">' + escapeHtml(text.evaluate) + '</a>';
      html += '<a class="uav-ai-source" href="' + escapeHtml(officialUrl) + '" target="_blank" rel="noopener noreferrer">' + escapeHtml(officialLabel) + '</a>';
      html += '<button type="button" class="uav-ai-contribute-price" data-solution-index="' + i + '"'
        + (savedContribution ? ' title="' + escapeHtml(savedContribution.currency + " " + savedContribution.amount + " / " + uiTextValue("contributionSaved")) + '" disabled' : '')
        + '>' + escapeHtml(uiTextValue(savedContribution ? "contributionSaved" : "contributePrice")) + '</button>';
      html += '<button type="button" class="uav-ai-use-manual" data-solution-index="' + i + '">' + escapeHtml(text.manual) + '</button>';
      html += '</div></article>';
    }
    html += '</div>';
    if ($existingMessage) { $existingMessage.html(html); return; }
    var $message = jQuery('<div class="uav-assistant-message assistant uav-ai-solutions-message"></div>').html(html);
    $message.data("solutionItems", state.solutionItems);
    jQuery(".uav-assistant-messages").append($message);
    jQuery(".uav-assistant-results-state").text(uiTextValue("resultsReady").replace("{count}", resultCount));
    showSolutionMessageFromTop($message.get(0));
  }

  function closePriceContribution() {
    jQuery(".uav-price-contribution").removeClass("is-open").attr("aria-hidden", "true");
    jQuery(".uav-price-contribution-form").removeClass("is-saving");
    jQuery(".uav-price-contribution-submit").prop("disabled", false);
    jQuery(".uav-price-contribution-status").removeClass("is-error is-success").text("");
  }

  function openPriceContribution(index) {
    var item = state.solutionItems[index];
    var candidate = item && item.candidate;
    var motor = candidate && candidate.motor;
    if (!motor) {
      return;
    }
    var sourceUrl = safeExternalUrl(motor.price_source_url);
    jQuery(".uav-price-contribution-index").val(index);
    jQuery(".uav-price-contribution-motor").text((motor.brand || "") + " " + (motor.model || ""));
    var english = currentLang() === "en";
    jQuery(".uav-price-contribution-amount").val(motor.unit_price_cny
      ? (Number(motor.unit_price_cny) / (english ? uavPriceUsdToCny : 1)).toFixed(2) : "");
    jQuery(".uav-price-contribution-currency").val(english ? "USD" : "CNY");
    jQuery(".uav-price-contribution-url").val(sourceUrl);
    jQuery(".uav-price-contribution-note").val("");
    jQuery(".uav-price-contribution-status").removeClass("is-error is-success").text("");
    jQuery(".uav-price-contribution").addClass("is-open").attr("aria-hidden", "false");
    jQuery(".uav-price-contribution-amount").focus();
  }

  function submitPriceContribution() {
    var index = parseInt(jQuery(".uav-price-contribution-index").val(), 10);
    var item = state.solutionItems[index];
    var candidate = item && item.candidate;
    var motor = candidate && candidate.motor;
    if (!motor) {
      closePriceContribution();
      return;
    }
    var amount = parseFloat(jQuery(".uav-price-contribution-amount").val());
    var currency = String(jQuery(".uav-price-contribution-currency").val() || "CNY");
    var sourceUrl = jQuery.trim(jQuery(".uav-price-contribution-url").val());
    var note = jQuery.trim(jQuery(".uav-price-contribution-note").val());
    var $status = jQuery(".uav-price-contribution-status");
    if (!isFinite(amount) || amount <= 0) {
      $status.addClass("is-error").text(uiTextValue("contributionInvalidPrice"));
      return;
    }
    if (!/^https?:\/\//i.test(sourceUrl)) {
      $status.addClass("is-error").text(uiTextValue("contributionInvalidUrl"));
      return;
    }
    var payload = {
      brand: motor.brand || "",
      model: motor.model || "",
      amount: Math.round(amount * 100) / 100,
      currency: currency,
      source_url: sourceUrl,
      note: note,
      session_id: getSessionId()
    };
    jQuery(".uav-price-contribution-form").addClass("is-saving");
    jQuery(".uav-price-contribution-submit").prop("disabled", true);
    $status.removeClass("is-error is-success").text(uiTextValue("contributionSaving"));
    window.fetch("php/MotorPriceContribution.php", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-Requested-With": "XMLHttpRequest" },
      body: JSON.stringify(payload)
    }).then(function (response) {
      return response.json().then(function (data) {
        if (!response.ok || !data || !data.success) {
          throw new Error(data && data.error ? data.error : "request_failed");
        }
        return data;
      });
    }).then(function () {
      item.contributionSaved = { currency: currency, amount: payload.amount };
      var priceText = currency + " " + payload.amount + " / " + uiTextValue("contributionSaved");
      var $card = jQuery('.uav-ai-solution[data-solution-index="' + index + '"]');
      $card.find(".uav-ai-contribute-price").attr("title", priceText);
      $card.find(".uav-ai-contribute-price").text(uiTextValue("contributionSaved")).prop("disabled", true);
      $status.removeClass("is-error").addClass("is-success").text(uiTextValue("contributionSuccess"));
      window.setTimeout(closePriceContribution, 1100);
    }).catch(function (error) {
      jQuery(".uav-price-contribution-form").removeClass("is-saving");
      jQuery(".uav-price-contribution-submit").prop("disabled", false);
      var code = error && error.message;
      var message = code === "motor_not_found" ? uiTextValue("contributionMotorUnavailable")
        : code === "invalid_source_url" ? uiTextValue("contributionInvalidUrl")
        : code === "invalid_amount" ? uiTextValue("contributionInvalidPrice")
        : code === "lookup_failed" || code === "write_failed" ? uiTextValue("contributionServiceError")
        : uiTextValue("contributionFailed");
      $status.removeClass("is-success").addClass("is-error").text(message);
    });
  }

  function runAiComparison(params, $summary) {
    var profiles = buildLocalParameterOptions(params);
    state.solutionProfiles = profiles;
    state.params = profiles[0];
    state.parsedOnce = true;
    newRequestId();
    resetFeedbackState();
    fillPage(profiles[0]);
    renderParams();
    if (!$summary) { $summary = addMissionSummary(params, state.activePrompt); }
    $summary.data("missionParams", cloneParams(params)).html(missionSummaryHtml(params, state.activePrompt));
    jQuery(".uav-mission-message button").prop("disabled", true);
    showTypingIndicator("comparisonLoading");
    setI18nStatus("comparisonLoading");
    return Promise.all(profiles.map(requestComparisonSolution)).then(function (responses) {
      hideTypingIndicator();
      var selected = chooseDistinctComparisonCandidates(responses, profiles);
      addComparisonSolutionCards(selected);
      saveSelectionHistory(state.activePrompt, params, selected);
      jQuery(".uav-assistant-feedback").show();
      setI18nStatus("comparisonDone");
    }).catch(function (error) {
      hideTypingIndicator();
      addMessage("assistant", (currentLang() === "en" ? "Selection failed: " : "选型计算失败：") + (error && error.message ? error.message : error));
      setI18nStatus("statusNoRecalc");
    }).then(function () {
      state.isParsing = false;
      if (!$summary.data("missionInactive")) { $summary.find("button").prop("disabled", false); }
    });
  }

  function localRuleMessageKey(warning) {
    var text = String(warning || "");
    if (text.indexOf("missing_api_key") !== -1) {
      return "aiMissingKeyMessage";
    }
    if (text.indexOf("curl_error") !== -1
      || text.indexOf("api_http_status") !== -1
      || text.indexOf("file_get_contents_failed") !== -1
      || text.indexOf("invalid_model") !== -1) {
      return "aiServiceFailedMessage";
    }
    return "localRuleMessage";
  }

  function runAfterParseAndCalculate(params) {
    state.pendingCompletionParams = null;
    state.pendingCompletionAssumptions = [];
    state.pendingCompletionText = "";
    runAiComparison(params);
  }


  function needsClarification(text) {
    var raw = String(text || "");
    var lower = raw.toLowerCase();
    var preferenceOnly = /(续航|长航时|轻量|整机轻|更轻|安全|余量|保守|效率|省电|载荷优先|续航优先)/.test(lower)
      && !/(六旋翼|四旋翼|八旋翼|多旋翼|载重|负载|载荷|\d+(\.\d+)?\s*(kg|公斤|千克)|海拔|高度|\d+(\.\d+)?\s*(分钟|min)|飞行速度|速度|m\/s|米每秒|km\/h)/.test(lower);
    if (preferenceOnly) {
      return true;
    }
    var hasFrame = /(六旋翼|四旋翼|八旋翼|多旋翼)/.test(lower);
    var hasPurpose = /(巡检|配送|航拍|测绘|植保|外卖|物流|电力|行业|农业|运输|城市间|城际|跨城|侦察|高速|速度|前飞|竞速)/.test(lower);
    var hasPayload = /(载重|负载|载荷|\d+(\.\d+)?\s*(kg|公斤|千克))/.test(lower);
    var hasEndurance = /(续航|悬停|\d+(\.\d+)?\s*(分钟|min))/.test(lower);
    var hasAltitude = /(海拔|高度|\d+(\.\d+)?\s*(m(?![a-zA-Z]|\s*\/\s*s)|米(?!\s*每秒)))/.test(lower);
    var hasSpeed = /(飞行速度|速度|前飞|巡航|speed)[^\d]{0,16}\d+(?:\.\d+)?|\d+(?:\.\d+)?\s*(m\/s|mps|米每秒|米\/秒|km\/h|kmh|公里每小时|公里\/小时|千米每小时|千米\/小时)/i.test(lower);
    var hasPreference = /(安全|余量|保守|轻量|效率|载荷优先|续航优先|长航时)/.test(lower);
    var score = 0;
    if (hasFrame) { score++; }
    if (hasPurpose) { score++; }
    if (hasPayload) { score++; }
    if (hasEndurance) { score++; }
    if (hasAltitude) { score++; }
    if (hasSpeed) { score++; }
    if (hasPreference) { score++; }
    return raw.length < 18 || score < 5 || !hasFrame || !hasPurpose || !hasPayload || !hasEndurance || !hasAltitude;
  }

  function askClarifyingQuestion(text) {
    addI18nMessage("assistant", "clarifyMessage");
    setI18nStatus("clarifyStatus");
  }

  function buildClarifiedText(text) {
    if (!state.pendingClarificationText) {
      return text;
    }
    if (isNewTaskReplacement(text)) {
      return text;
    }
    return state.pendingClarificationText + "\n" + uiTextValue("supplementPrefix") + text;
  }

  function requestCompletionConfirmation(text) {
    state.isParsing = true;
    state.activePrompt = String(text || "");
    setI18nStatus("completionLoading");
    showTypingIndicator("completionLoading");
    callAiParse(text).then(function (params) {
      hideTypingIndicator();
      var completion = inferCompletionParams(text);
      var source = params.__parse_source === "local_rule" ? "local" : "ai";
      params = normalizeAiParams(params, completion.params);
      if (!params.preference_levels) {
        params.preference_levels = completion.params.preference_levels;
      }
      var options = params.__options || buildLocalParameterOptions(params);
      state.params = options[0] || params;
      state.pendingCompletionText = text;
      renderParams();
      addParameterOptions(options, source);
      setI18nStatus("optionsStatus");
      state.isParsing = false;
    }).catch(function (error) {
      hideTypingIndicator();
      var completion = inferCompletionParams(text);
      var localOptions = buildLocalParameterOptions(completion.params);
      state.params = localOptions[0];
      state.pendingCompletionText = text;
      renderParams();
      var sourceNotice = error && (error.code === "rate_limit_exceeded" || error.code === "ip_blocked")
        ? error.message
        : "";
      addParameterOptions(localOptions, "local", sourceNotice);
      setI18nStatus("optionsStatus");
      state.isParsing = false;
    });
  }

  function handleParse() {
    var text = jQuery.trim(jQuery(".uav-assistant-textarea").val());
    if (!text) {
      setI18nStatus("needInput");
      return;
    }
    if (state.isParsing) {
      return;
    }
    var parseText = buildClarifiedText(text);
    state.activePrompt = parseText;
    resolveCompletionCards();
    state.isParsing = true;
    addMessage("user", text);
    jQuery(".uav-assistant-textarea").val("");
    setI18nStatus("understanding");
    showTypingIndicator();
    state.pendingClarificationText = "";
    state.requireConfirmationFlow = false;
    state.pendingCompletionParams = null;
    state.pendingCompletionAssumptions = [];
    state.pendingCompletionText = "";

    callAiParse(parseText).then(function (params) {
      hideTypingIndicator();
      if (params.__parse_source === "local_rule") {
        if (window.console && window.console.warn && params.__parse_warning) {
          window.console.warn("AI parse fell back to local rules:", params.__parse_warning);
        }
        addI18nMessage("assistant", localRuleMessageKey(params.__parse_warning));
      } else {
        addI18nMessage("assistant", "aiParsedMessage");
      }
      prepareMissionConfirmation(params, parseText);
    }).catch(function (error) {
      hideTypingIndicator();
      var fallbackParams = inferCompletionParams(parseText).params;
      fallbackParams.__parse_source = "local_rule";
      addI18nMessage("assistant", "parseFallbackPrefix", error && error.message ? error.message : error);
      prepareMissionConfirmation(fallbackParams, parseText);
    });
  }

  function setDesignMode(mode, focusInput) {
    var manual = mode === "manual";
    jQuery("body").toggleClass("design-mode-manual", manual);
    jQuery("#designModeAi").attr("aria-selected", manual ? "false" : "true");
    jQuery("#designModeManual").attr("aria-selected", manual ? "true" : "false");
    jQuery("#aiExperienceSlot").attr("aria-hidden", manual ? "true" : "false");
    jQuery("#manualDesignWorkspace").attr("aria-hidden", manual ? "false" : "true");
    if (!manual && focusInput !== false) {
      jQuery(".uav-assistant-textarea").focus();
    }
  }

  function initDesignModeControls() {
    if (!jQuery("#designModeAi").length) {
      return;
    }
    jQuery("#designModeAi").on("click", function () { setDesignMode("ai", true); });
    jQuery("#designModeManual").on("click", function () { setDesignMode("manual", false); });
    setDesignMode("ai", false);
  }

  function buildWidget() {
    var html = ''
      + '<div class="uav-assistant-root">'
      + '  <button type="button" class="uav-assistant-toggle">' + uiTextValue("toggle") + '</button>'
      + '</div>'
      + '<div class="uav-assistant-panel">'
      + '    <div class="uav-assistant-header" title="' + uiTextValue("panelTitle") + '">'
      + '      <div>'
      + '        <div class="uav-assistant-title">' + uiTextValue("panelTitle") + '</div>'
      + '      </div>'
      + '      <div class="uav-assistant-header-actions">'
      + '        <button type="button" class="uav-assistant-history-toggle" title="' + uiTextValue("history") + '" aria-label="' + uiTextValue("history") + '" aria-expanded="false"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 1 1-7.1 2.9L2 7.8V2h5.8L5.9 3.9A8.5 8.5 0 1 0 12 3.5V2zm-.8 5h1.6v5.3l4 2.3-.8 1.4-4.8-2.8V7z"/></svg></button>'
      + '        <button type="button" class="uav-assistant-clear" data-action="reset" title="' + uiTextValue("resetChat") + '" aria-label="' + uiTextValue("resetChat") + '"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3h6l1 2h4v2H4V5h4l1-2zM6 9h12l-1 12H7L6 9zm3.5 2v8H11v-8H9.5zm3.5 0v8h1.5v-8H13z"/></svg></button>'
      + '        <button type="button" class="uav-assistant-close" title="' + uiTextValue("collapse") + '">×</button>'
      + '      </div>'
      + '    </div>'
      + '    <div class="uav-assistant-body">'
      + '      <section class="uav-assistant-history" aria-hidden="true">'
      + '        <div class="uav-assistant-history-head"><div><strong>' + uiTextValue("historyTitle") + '</strong><span class="uav-assistant-history-count">0</span></div><button type="button" class="uav-assistant-history-close" aria-label="' + uiTextValue("collapse") + '">&times;</button></div>'
      + '        <div class="uav-assistant-history-list"></div>'
      + '      </section>'
      + '      <div class="uav-assistant-side">'
      + '        <div class="uav-assistant-params">'
      + '          <div class="uav-assistant-params-title">' + uiTextValue("paramsTitle") + '</div>'
      + '          <div class="uav-assistant-param-grid"></div>'
      + '          <div class="uav-assistant-pref-title">' + uiTextValue("prefTitle") + '</div>'
      + '          <div class="uav-assistant-pref-grid"></div>'
      + '        </div>'
      + '      </div>'
      + '      <div class="uav-assistant-chat">'
      + '        <div class="uav-assistant-results-bar"><strong>' + uiTextValue("resultsTitle") + '</strong><span class="uav-assistant-results-state">' + uiTextValue("resultsWaiting") + '</span></div>'
      + '        <div class="uav-assistant-messages"></div>'
      + '        <div class="uav-assistant-input-area">'
      + '          <div class="uav-assistant-composer">'
      + '            <textarea class="uav-assistant-textarea" placeholder="' + escapeHtml(uiTextValue("inputPlaceholder")) + '"></textarea>'
      + '            <div class="uav-assistant-actions">'
      + '              <button type="button" class="uav-assistant-send" data-action="send" title="' + uiTextValue("send") + '" aria-label="' + uiTextValue("send") + '"><span class="uav-assistant-send-stem"></span><span class="uav-assistant-send-head"></span></button>'
      + '            </div>'
      + '          </div>'
      + '          <div class="uav-assistant-feedback">'
      + '            <div class="uav-assistant-feedback-title">' + uiTextValue("feedbackTitle") + '</div>'
      + '            <div class="uav-assistant-feedback-actions">'
      + '              <button type="button" class="uav-assistant-feedback-button positive" data-rating="useful">' + uiTextValue("useful") + '</button>'
      + '              <button type="button" class="uav-assistant-feedback-button negative" data-rating="not_suitable">' + uiTextValue("notSuitable") + '</button>'
      + '            </div>'
      + '            <div class="uav-assistant-feedback-reasons">'
      + '              <button type="button" class="uav-assistant-feedback-tag" data-tag="more_endurance">' + uiTextValue("tagEndurance") + '</button>'
      + '              <button type="button" class="uav-assistant-feedback-tag" data-tag="more_payload">' + uiTextValue("tagPayload") + '</button>'
      + '              <button type="button" class="uav-assistant-feedback-tag" data-tag="more_safety">' + uiTextValue("tagSafety") + '</button>'
      + '              <button type="button" class="uav-assistant-feedback-tag" data-tag="more_speed">' + uiTextValue("tagSpeed") + '</button>'
      + '              <button type="button" class="uav-assistant-feedback-tag" data-tag="more_lightweight">' + uiTextValue("tagLightweight") + '</button>'
      + '              <button type="button" class="uav-assistant-feedback-tag" data-tag="top1_unreasonable">' + uiTextValue("tagTop1") + '</button>'
      + '              <button type="button" class="uav-assistant-feedback-tag" data-tag="too_few_results">' + uiTextValue("tagFew") + '</button>'
      + '            </div>'
      + '            <textarea class="uav-assistant-feedback-note" placeholder="' + escapeHtml(uiTextValue("feedbackPlaceholder")) + '"></textarea>'
      + '            <button type="button" class="uav-assistant-feedback-submit">' + uiTextValue("feedbackSubmit") + '</button>'
      + '            <div class="uav-assistant-feedback-done">' + uiTextValue("feedbackDone") + '</div>'
      + '          </div>'
      + '          <div class="uav-assistant-status"></div>'
      + '        </div>'
      + '      </div>'
      + '    </div>'
      + '    <div class="uav-price-contribution" aria-hidden="true">'
      + '      <form class="uav-price-contribution-form">'
      + '        <div class="uav-price-contribution-head"><strong>' + uiTextValue("contributionTitle") + '</strong><button type="button" class="uav-price-contribution-close" aria-label="' + uiTextValue("contributionCancel") + '">&times;</button></div>'
      + '        <input type="hidden" class="uav-price-contribution-index" value="">'
      + '        <label><span data-i18n-key="contributionMotor">' + uiTextValue("contributionMotor") + '</span><b class="uav-price-contribution-motor"></b></label>'
      + '        <div class="uav-price-contribution-price-row">'
      + '          <label><span data-i18n-key="contributionUnitPrice">' + uiTextValue("contributionUnitPrice") + '</span><input class="uav-price-contribution-amount" type="number" min="0.01" max="1000000" step="0.01" required></label>'
      + '          <label><span data-i18n-key="contributionCurrency">' + uiTextValue("contributionCurrency") + '</span><select class="uav-price-contribution-currency"><option value="CNY">CNY</option><option value="USD">USD</option><option value="EUR">EUR</option><option value="CHF">CHF</option><option value="JPY">JPY</option></select></label>'
      + '        </div>'
      + '        <label><span data-i18n-key="contributionSource">' + uiTextValue("contributionSource") + '</span><input class="uav-price-contribution-url" type="url" maxlength="1000" placeholder="' + escapeHtml(uiTextValue("contributionSourcePlaceholder")) + '" required></label>'
      + '        <label><span data-i18n-key="contributionNote">' + uiTextValue("contributionNote") + '</span><textarea class="uav-price-contribution-note" maxlength="500" placeholder="' + escapeHtml(uiTextValue("contributionNotePlaceholder")) + '"></textarea></label>'
      + '        <div class="uav-price-contribution-status" role="status" aria-live="polite"></div>'
      + '        <div class="uav-price-contribution-actions"><button type="button" class="uav-price-contribution-cancel">' + uiTextValue("contributionCancel") + '</button><button type="submit" class="uav-price-contribution-submit">' + uiTextValue("contributionSubmit") + '</button></div>'
      + '      </form>'
      + '    </div>'
      + '  </div>';

    var nodes = jQuery(html);
    if (jQuery("#aiExperienceSlot").length > 0) {
      jQuery("#aiExperienceSlot").empty().append(nodes.filter(".uav-assistant-panel").addClass("is-open").show());
      initDesignModeControls();
    } else if (jQuery("#aiAssistantSlot").length > 0 && jQuery("#inlinePanelSlot").length > 0) {
      jQuery("#aiAssistantSlot").html(nodes.filter(".uav-assistant-root"));
      jQuery("#inlinePanelSlot").append(nodes.filter(".uav-assistant-panel"));
    } else {
      jQuery("body").append(nodes);
    }
    state.params = getPageParams();
    renderParams();
    addI18nMessage("assistant", "welcome");

    jQuery(".uav-assistant-toggle").on("click", function () {
      var open = !jQuery(".uav-assistant-panel").hasClass("is-open");
      jQuery("#selectionV2Panel").stop(true, true).slideUp(120);
      jQuery("#selectionV2Toggle").removeClass("is-open");
      jQuery(".uav-assistant-root").toggleClass("is-open", open);
      jQuery(".uav-assistant-panel").toggleClass("is-open", open).toggle(open);
      renderParams();
      if (open) {
        jQuery(".uav-assistant-textarea").focus();
      }
    });

    jQuery(".uav-assistant-close").on("click", function () {
      setSelectionHistoryOpen(false);
      jQuery(".uav-assistant-root").removeClass("is-open");
      jQuery(".uav-assistant-panel").removeClass("is-open");
    });

    jQuery(".uav-assistant-history-toggle").on("click", function () {
      setSelectionHistoryOpen(!jQuery(".uav-assistant-history").hasClass("is-open"));
    });

    jQuery(".uav-assistant-history-close").on("click", function () {
      setSelectionHistoryOpen(false);
    });

    jQuery(".uav-assistant-history-list").on("click", ".uav-history-view", function () {
      if (state.isParsing) { return; }
      showSelectionHistoryRecord(String(jQuery(this).attr("data-history-id") || ""));
    });

    jQuery(".uav-assistant-history-list").on("click", ".uav-history-delete", function () {
      var id = String(jQuery(this).attr("data-history-id") || "");
      if (!id || !window.confirm(uiTextValue("historyDeleteConfirm"))) {
        return;
      }
      storeSelectionHistory(loadSelectionHistory().filter(function (record) { return record && record.id !== id; }));
      renderSelectionHistory();
    });

    jQuery(".uav-assistant-actions").on("click", ".uav-assistant-send", function () {
      handleParse();
    });

    jQuery(".uav-assistant-messages").on("click", ".uav-mission-edit", function () {
      var $message = jQuery(this).closest(".uav-mission-message");
      if (state.isParsing || $message.data("missionInactive")) { return; }
      $message.find(".uav-mission-editor").html(missionEditorHtml($message.data("missionParams"))).prop("hidden", false);
      $message.find(".uav-mission-summary > .uav-mission-actions").hide();
      $message.find("input").first().focus();
      showSolutionMessageFromTop($message.get(0));
    });
    jQuery(".uav-assistant-messages").on("click", ".uav-mission-edit-cancel", function () {
      var $message = jQuery(this).closest(".uav-mission-message");
      $message.find(".uav-mission-editor").empty().prop("hidden", true);
      $message.find(".uav-mission-summary > .uav-mission-actions").show();
    });
    jQuery(".uav-assistant-messages").on("submit", ".uav-mission-edit-form", function (event) {
      event.preventDefault();
      var $message = jQuery(this).closest(".uav-mission-message");
      if (!state.isParsing && !$message.data("missionInactive")) { saveMissionEdits($message); }
    });
    jQuery(".uav-assistant-messages").on("click", ".uav-mission-confirm", function () {
      var $message = jQuery(this).closest(".uav-mission-message");
      if (state.isParsing || $message.data("missionInactive")) { return; }
      state.isParsing = true;
      var params = cloneParams($message.data("missionParams"));
      params.__mission_confirmed = true;
      state.activePrompt = $message.data("missionPrompt");
      $message.nextUntil(".uav-mission-message", ".uav-ai-solutions-message").remove();
      runAiComparison(params, $message);
    });

    jQuery(".uav-assistant-messages").on("click", ".uav-ai-use-manual", function () {
      var index = parseInt(jQuery(this).attr("data-solution-index"), 10);
      if (!isNaN(index) && state.solutionProfiles[index]) {
        state.params = state.solutionProfiles[index];
        fillPage(state.params);
        applyUnifiedV2PreferenceForParams(state.params);
        renderParams();
      }
      setDesignMode("manual");
    });

    jQuery(".uav-assistant-messages").on("click", ".uav-ai-contribute-price", function () {
      var index = parseInt(jQuery(this).attr("data-solution-index"), 10);
      if (!isNaN(index)) {
        openPriceContribution(index);
      }
    });

    jQuery(".uav-price-contribution-form").on("submit", function (event) {
      event.preventDefault();
      submitPriceContribution();
    });
    jQuery(".uav-price-contribution-currency").on("change", function () {
      jQuery(".uav-price-contribution-amount").val("");
    });

    jQuery(".uav-price-contribution-close,.uav-price-contribution-cancel").on("click", closePriceContribution);
    jQuery(".uav-price-contribution").on("click", function (event) {
      if (event.target === this) {
        closePriceContribution();
      }
    });

    jQuery(".uav-assistant-messages").on("click", ".uav-assistant-option-choose", function () {
      var index = parseInt(jQuery(this).attr("data-option-index"), 10);
      if (isNaN(index) || !state.pendingOptions[index]) {
        setI18nStatus("noPendingPlan");
        return;
      }
      var params = state.pendingOptions[index];
      var optionId = params.option_id || (index === 1 ? "endurance" : (index === 2 ? "capacity" : "balanced"));
      resolveCompletionCards();
      addMessage("user", optionText(optionId, ""));
      state.pendingOptions = [];
      state.pendingCompletionParams = null;
      state.pendingCompletionAssumptions = [];
      state.pendingCompletionText = "";
      state.pendingClarificationText = "";
      state.requireConfirmationFlow = false;
      state.params = params;
      setI18nStatus("optionSelected");
      runAfterParseAndCalculate(params);
    });

    jQuery(".uav-assistant-messages").on("click", ".uav-assistant-confirm-yes", function () {
      if (!state.pendingCompletionParams) {
        setI18nStatus("noPendingPlan");
        return;
      }
      resolveCompletionCards();
      addI18nMessage("user", "confirmYesUser");
      addI18nMessage("assistant", "confirmStart");
      var params = state.pendingCompletionParams;
      state.pendingCompletionParams = null;
      state.pendingCompletionAssumptions = [];
      state.pendingCompletionText = "";
      state.pendingClarificationText = "";
      state.requireConfirmationFlow = false;
      runAfterParseAndCalculate(params);
    });

    jQuery(".uav-assistant-messages").on("click", ".uav-assistant-confirm-no", function () {
      resolveCompletionCards();
      state.pendingCompletionParams = null;
      state.pendingCompletionAssumptions = [];
      state.pendingCompletionText = "";
      state.requireConfirmationFlow = true;
      addI18nMessage("user", "confirmNoUser");
      renderParams();
      askClarifyingQuestion(state.pendingClarificationText);
      jQuery(".uav-assistant-textarea").focus();
    });

    jQuery(".uav-assistant-panel").on("click", "[data-action='reset']", function () {
      var action = jQuery(this).data("action");
      if (action === "reset") {
        if (state.isParsing) { return; }
        setSelectionHistoryOpen(false);
        jQuery(".uav-assistant-messages").empty();
        jQuery(".uav-assistant-textarea").val("");
        state.params = getPageParams();
        state.parsedOnce = false;
        state.requireConfirmationFlow = false;
        state.pendingCompletionParams = null;
        state.pendingOptions = [];
        state.solutionItems = [];
        state.pendingCompletionAssumptions = [];
        state.pendingCompletionText = "";
        state.pendingClarificationText = "";
        state.activePrompt = "";
        resetFeedbackState();
        jQuery(".uav-assistant-feedback").hide();
        jQuery(".uav-assistant-results-state").text(uiTextValue("resultsWaiting"));
        closePriceContribution();
        renderParams();
        addI18nMessage("assistant", "resetDone");
        setStatus("");
      }
    });

    jQuery(".uav-assistant-feedback-button").on("click", function () {
      var rating = jQuery(this).data("rating");
      if (rating === "useful") {
        submitFeedback("useful", ["top_results_ok"]);
      } else {
        jQuery(".uav-assistant-root").addClass("is-feedback-expanded");
        jQuery(".uav-assistant-feedback").show();
        jQuery(".uav-assistant-feedback-button").removeClass("is-selected");
        jQuery(this).addClass("is-selected");
        jQuery(".uav-assistant-feedback-reasons").addClass("is-open");
        jQuery(".uav-assistant-feedback-note,.uav-assistant-feedback-submit").addClass("is-open");
        setI18nStatus("feedbackNeedReason");
        jQuery(".uav-assistant-feedback-note").focus();
        scrollPanelToBottom();
      }
    });

    jQuery(".uav-assistant-feedback-tag").on("click", function () {
      var tag = jQuery(this).data("tag");
      submitFeedback("not_suitable", [tag], jQuery.trim(jQuery(".uav-assistant-feedback-note").val()));
    });

    jQuery(".uav-assistant-feedback-submit").on("click", function () {
      var note = jQuery.trim(jQuery(".uav-assistant-feedback-note").val());
      if (!note) {
        setI18nStatus("feedbackNeedText");
        return;
      }
      submitFeedback("not_suitable", ["free_text"], note);
    });

    jQuery(".uav-assistant-textarea").on("keydown", function (event) {
      if (event.keyCode === 13 && !event.shiftKey) {
        event.preventDefault();
        handleParse();
      } else if (event.ctrlKey && event.keyCode === 13) {
        handleParse();
      }
    });

    jQuery(document).on("keydown.uavPriceContribution", function (event) {
      if (event.keyCode === 27 && jQuery(".uav-price-contribution").hasClass("is-open")) {
        closePriceContribution();
      }
    });
  }

  function applyAssistantLanguage() {
    refreshLanguageData();
    jQuery(".uav-assistant-toggle").text(uiTextValue("toggle"));
    jQuery(".uav-assistant-header").attr("title", uiTextValue("panelTitle"));
    jQuery(".uav-assistant-title").text(uiTextValue("panelTitle"));
    jQuery(".uav-assistant-history-toggle").attr("title", uiTextValue("history")).attr("aria-label", uiTextValue("history"));
    jQuery(".uav-assistant-history-head strong").text(uiTextValue("historyTitle"));
    jQuery(".uav-assistant-history-close").attr("aria-label", uiTextValue("collapse"));
    jQuery(".uav-assistant-results-bar strong").text(uiTextValue("resultsTitle"));
    var $lastSolutions = jQuery(".uav-ai-solutions-message").last();
    var resultCount = $lastSolutions.find(".uav-ai-solution").length;
    var $lastMission = jQuery(".uav-mission-message").last();
    jQuery(".uav-assistant-results-state").text($lastSolutions.length
      ? uiTextValue("resultsReady").replace("{count}", resultCount)
      : ($lastMission.length && !$lastMission.data("missionInactive") && !state.isParsing
        ? uiTextValue("resultsAwaitingConfirmation") : uiTextValue("resultsWaiting")));
    jQuery(".uav-assistant-close").attr("title", uiTextValue("collapse"));
    jQuery(".uav-assistant-params-title").text(uiTextValue("paramsTitle"));
    jQuery(".uav-assistant-pref-title").text(uiTextValue("prefTitle"));
    jQuery(".uav-assistant-textarea").attr("placeholder", uiTextValue("inputPlaceholder"));
    jQuery(".uav-assistant-clear").attr("title", uiTextValue("resetChat")).attr("aria-label", uiTextValue("resetChat"));
    jQuery(".uav-assistant-send").attr("title", uiTextValue("send")).attr("aria-label", uiTextValue("send"));
    jQuery(".uav-assistant-typing").each(function () {
      var $tip = jQuery(this);
      $tip.find(".uav-assistant-typing-text").text(uiTextValue($tip.attr("data-typing-key") || "understanding"));
    });
    jQuery(".uav-assistant-feedback-title").text(uiTextValue("feedbackTitle"));
    jQuery('.uav-assistant-feedback-button[data-rating="useful"]').text(uiTextValue("useful"));
    jQuery('.uav-assistant-feedback-button[data-rating="not_suitable"]').text(uiTextValue("notSuitable"));
    jQuery('.uav-assistant-feedback-tag[data-tag="more_endurance"]').text(uiTextValue("tagEndurance"));
    jQuery('.uav-assistant-feedback-tag[data-tag="more_payload"]').text(uiTextValue("tagPayload"));
    jQuery('.uav-assistant-feedback-tag[data-tag="more_safety"]').text(uiTextValue("tagSafety"));
    jQuery('.uav-assistant-feedback-tag[data-tag="more_speed"]').text(uiTextValue("tagSpeed"));
    jQuery('.uav-assistant-feedback-tag[data-tag="more_lightweight"]').text(uiTextValue("tagLightweight"));
    jQuery('.uav-assistant-feedback-tag[data-tag="top1_unreasonable"]').text(uiTextValue("tagTop1"));
    jQuery('.uav-assistant-feedback-tag[data-tag="too_few_results"]').text(uiTextValue("tagFew"));
    jQuery(".uav-assistant-feedback-note").attr("placeholder", uiTextValue("feedbackPlaceholder"));
    jQuery(".uav-assistant-feedback-submit").text(uiTextValue("feedbackSubmit"));
    jQuery(".uav-assistant-feedback-done").text(uiTextValue("feedbackDone"));
    jQuery(".uav-price-contribution-head strong").text(uiTextValue("contributionTitle"));
    jQuery(".uav-price-contribution-close").attr("aria-label", uiTextValue("contributionCancel"));
    jQuery(".uav-price-contribution-cancel").text(uiTextValue("contributionCancel"));
    jQuery(".uav-price-contribution-submit").text(uiTextValue("contributionSubmit"));
    jQuery(".uav-price-contribution [data-i18n-key]").each(function () {
      jQuery(this).text(uiTextValue(jQuery(this).attr("data-i18n-key")));
    });
    jQuery(".uav-price-contribution-url").attr("placeholder", uiTextValue("contributionSourcePlaceholder"));
    jQuery(".uav-price-contribution-note").attr("placeholder", uiTextValue("contributionNotePlaceholder"));
    renderParams();
    refreshTranslatableMessages();
    jQuery(".uav-mission-message").each(function () {
      var $message = jQuery(this);
      // Keep in-progress edits intact when language changes.
      if (!$message.find(".uav-mission-edit-form").length) {
        $message.html(missionSummaryHtml($message.data("missionParams"), $message.data("missionPrompt"), $message.data("missionInactive")));
        if (state.isParsing) { $message.find("button").prop("disabled", true); }
      }
    });
    jQuery(".uav-ai-solutions-message").each(function () {
      var $message = jQuery(this);
      var items = $message.data("solutionItems");
      if (items) { addComparisonSolutionCards(items, $message); }
    });
    if (jQuery(".uav-assistant-history-list").length) { renderSelectionHistory(); }
    refreshTranslatableStatus();
    rerenderPendingCompletionCard();
  }

  window.applyUavAssistantLang = applyAssistantLanguage;

  ready(function () {
    if (!window.jQuery) {
      return;
    }
    if (!isUnifiedV2Mode()) {
      return;
    }
    buildWidget();
  });
})();
