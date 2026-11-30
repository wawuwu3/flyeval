(function($) {
  var api = 'php/EnduranceEval.php';
  var dict = {
    zh: {
      heading: '多旋翼性能评估',
      legacyEntry: '旧版入口',
      aeroCoefLabel: '气动阻力系数',
      droneTitle: '机体总览',
      droneHint: '随结构实时重画 · 点击部件跳转对应输入行',
      ovFrameLabel: '动力布局',
      ovEscLabel: '推荐电调',
      ovRangeLabel: '总拉力范围',
      curveTotalTitle: '整机 · 油门-总拉力曲线',
      curveSingleTitle: '单桨 · 油门-拉力曲线',
      curveTabTotal: '整机',
      curveTabSingle: '单桨',
      curveHovLabel: '悬停油门（计算后）',
      curveSrcLabel: '曲线数据来源',
      curveMaxLabel: '满油门拉力',
      curveLockTitle: '曲线待生成',
      curveLockHint: '请先选择 电机品牌 / 型号 / 螺旋桨 / 电池串数',
      curveSrcCsv: 'UAVProp-10K 实测插值',
      curveSrcFormula: '解析模型估算',
      curveSrcDual: '实测插值 + 全油门拟合',
      curveLegendMeasured: '实测插值',
      curveLegendFitted: '模型拟合',
      recTitle: '配置建议',
      recCurrent: '浏览器当前值',
      recRecommended: '系统推荐值',
      recUse: '采用推荐值',
      recKeep: '保留当前值',
      curveMotorsSuffix: ' 电机',
      saveXml: '保存 XML',
      xmlHelp: '如何使用 XML',
      xmlHelpTitle: '如何使用 XML',
      xmlHelpBody: '<p>该 XML 是无人机动力学模型参数文件，需要通过 RflySim 平台核心仿真引擎 CopterSim 调用，使用方法简单说明如下：</p><ol><li>下载 RflySim 平台。下载链接可以通过<a href="download.html" target="_blank" rel="noopener">“下载”页面</a>获取。</li><li>将保存的 XML 复制到 <code>【平台安装盘】:\\PX4PSP\\CopterSim\\external\\XML</code> 路径下。</li><li>修改平台仿真启动脚本中的 <code>DLLModel</code> 参数为 XML 文件的全称。假设保存的 XML 名称是 <code>Antigravity_MT2814_KV770</code>，那么修改 <code>DLLModel</code> 参数为 <code>Antigravity_MT2814_KV770.xml</code>。</li><li>再次启动仿真脚本即可以使用保存的 XML 进行仿真。</li></ol>',
      xmlHelpCloseLabel: '关闭 XML 使用说明',
      xmlHelpConfirm: '知道了',
      xmlNoResult: '请先点击「计算」得到控制模型参数，再导出 XML。',
      resultHeading: '评估结果',
      pageTitle: 'flyeval - 多旋翼性能评估|动力系统评估|飞行在线评测|性能评测',
      pageDescription: '多旋翼无人机指定动力组合性能评估页面。',
      pageKeywords: 'flyeval,无人机,多旋翼,续航评估,悬停时间,电机,螺旋桨,电调,电池',
      frame: '旋翼结构',
      frameTri: '三旋翼',
      frameY6: 'Y6 共轴六旋翼',
      frameQuad: '四旋翼',
      frameHexa: '六旋翼',
      frameX8: '共轴八旋翼',
      frameOcto: '八旋翼',
      weightMode: '重量类型',
      weightMode0: '整机重量（含全部部件）',
      weightMode1: '负载重量（不含动力系统和机架）',
      weightMode2: '机架+负载重量（不含动力系统）',
      weightLabel0: '整机重量',
      weightLabel1: '负载重量',
      weightLabel2: '机架+负载重量',
      estimatedWeightLabel0: '预计整机重量',
      estimatedWeightLabel1: '预计负载重量',
      estimatedWeightLabel2: '预计机架+负载重量',
      weightTitle0: '整机重量包含机架、动力系统、电池和负载。',
      weightTitle1: '负载重量不含动力系统和机架，计算时会自动估算机架/结构重量。',
      weightTitle2: '机架+负载重量不含动力系统，计算时会叠加电机、螺旋桨、电调和电池重量。',
      estimatingWeight: '正在估算...',
      weightRangeHint: '建议 {min}–{max} kg',
      weightOutOfRange: '建议 {min}-{max}kg',
      frameHelp: '多旋翼机架结构。',
      weightModeHelp: '选择当前输入重量的口径，计算时会换算为整机重量。',
      estimatedWeightHelp: '根据当前动力组合、电池和重量口径预估的合理输入范围。',
      frameSize: '机架轴距',
      frameSizeHelp: '电机最大外接圆直径；四旋翼通常为两对侧电机距离。',
      aeroShape: '气动外形',
      aeroShapeHelp: '飞机气动外形的经验等级，用于估算机身阻力、最大平飞速度和航程。',
      aeroShape0: '非常好',
      aeroShape1: '好',
      aeroShape2: '一般',
      aeroShape3: '差',
      aeroShape4: '很差',
      aeroShapeCustom: '自定义',
      aeroCustomHelp: '气动阻力系数：会显著影响最大速度和飞行距离。它是由「阻力/速度²」拟合的近似参数，计算公式 Cd = D/V²（D 为阻力，V 为飞行速度）；数值越大阻力越大，典型 1.8–3.0。',
      altitude: '飞行海拔',
      altitudeHelp: '飞机预定飞行的海拔高度。',
      temperature: '空气温度',
      temperatureHelp: '飞行时空气温度。',
      auxCurrent: '飞控&附件电流',
      auxCurrentHelp: '飞控、接收机、云台等小功率附件的耗电电流。若机上还有机载计算板卡等大功率设备，需按实际功率换算后加进来（附加电流 = 功率 ÷ 电压；例：OrinNX 平均 24W、12V 供电 → 约 2A）。也可在起飞前用飞控内置电流传感器读到的静态电流直接填入。',
      motorBrand: '电机品牌',
      motorBrandHelp: '选择电机品牌。',
      motorModel: '电机型号',
      motorModelHelp: '从所选电机品牌下选择电机型号。',
      propModel: '螺旋桨型号',
      propModelHelp: '选择与当前电机型号匹配的螺旋桨测试组合。',
      escModel: '推荐电调',
      escModelHelp: '根据当前动力组合给出推荐电调。',
      thrustRange: '预计拉力范围',
      thrustRangeHelp: '当前构型总拉力的 50%-80% 油门参考工作区间。',
      batteryCells: '电池串数',
      batteryCellsHelp: '选择当前动力组合可用的电池串数。',
      batteryType: '电池类型',
      batteryTypeHelp: '选择电池化学类型，用于补充电池电压、能量密度和内阻模型。',
      batteryCapacity: '电池容量',
      batteryCapacityHelp: '电池标称容量，单位 mAh。',
      batteryWeight: '电池重量',
      batteryWeightHelp: '电池包实际重量；不填时按当前电池类型的能量密度估算。',
      calculate: '计算',
      choose: '请选择',
      selectBrandFirst: '请先选择电机品牌',
      selectModelFirst: '请先选择电机型号',
      selectPropFirst: '请先选择螺旋桨型号',
      selectCellsFirst: '请先选择电池串数',
      loadingModels: '正在读取电机型号...',
      loadingProps: '正在读取螺旋桨型号...',
      loadingCells: '正在读取电池串数...',
      chooseMotorModel: '请选择电机型号',
      choosePropModel: '请选择螺旋桨型号',
      chooseCells: '请选择电池串数',
      dbError: '数据读取失败',
      apiError: '无法连接续航评估接口',
      needBrand: '请选择电机品牌。',
      needModel: '请选择电机型号。',
      needProp: '请选择螺旋桨型号。',
      needCells: '请选择电池串数。',
      needWeight: '请输入有效重量。',
      needFrameSize: '请输入有效机架轴距。',
      needAeroCustom: '请输入有效气动阻力系数。',
      needBatteryCapacity: '请输入有效电池容量。',
      needBatteryWeight: '电池重量可以不填；如果填写，请输入有效重量。',
      calculating: '正在计算...',
      calcFailed: '计算失败',
      calcDone: '计算完成。',
      calcRequestFailed: '计算接口请求失败。',
      thrustRangePlaceholder: '选完动力系统后显示',
      legacyUiBtn: '旧版算法',
      legacyUiBtnTitle: '在书稿算法基础上，经参数调优与模型辨识，结果相对更准。',
      paperAlgoBtn: '书稿算法',
      paperAlgoBtnTitle: '纯按书稿/论文公式推导、未经校准，结果与模型可能与实际有偏差，但最贴合书稿公式的完整推导。',
      thrustRangeLoading: '正在估算...',
      thrustRangeUnitTitle: '50%油门单套拉力范围：{range}kg',
      thrustSingleTitle: '50%油门单套拉力：{value}kg',
      thrustRangeTotalTitle: '当前构型总拉力参考区间，50%-80%油门：{range}kg',
      batteryWeightPlaceholder: '不填则估算',
      rHoverTime: '预计悬停时间',
      rTotalCurrent: '总悬停电流',
      rMotorBrand: '电机品牌',
      rMotorModel: '电机型号',
      rPropModel: '螺旋桨型号',
      rEsc: '电调型号',
      rBatteryType: '电池类型',
      rBatteryCapacity: '电池容量',
      rBatteryCells: '电池串数',
      rBatteryVoltage: '电池标称电压',
      rWeightModeLabel: '输入重量口径',
      rImplicitFrameMass: '隐含机架/结构重量',
      rTotalWeight: '计算总重',
      rPowerMass: '动力系统总重',
      rPowerComboMass: '电机+桨+电调重量',
      rBatteryMass: '电池重量',
      rBatteryCalcVoltage: '电池计算电压',
      rVoltageRatio: '电压映射倍率',
      rUsableRatio: '可用电量比例',
      rSingleCurrent: '单电机悬停电流',
      rCurrentUsage: '电流使用率',
      rThrustRatio: '推力余量',
      rHoverEff: '悬停效率',
      rHoverThrottle: '估算悬停油门',
      manualInput: '手动输入',
      estimatedMass: '按能量密度估算',
      weightModeLabel0: '整机重量（含全部部件）',
      weightModeLabel1: '负载重量（不含动力系统和机架）',
      weightModeLabel2: '机架+负载重量（不含动力系统）',
      batteryTypeLipo: '普通 LiPo',
      batteryTypeLipoOption: '普通 LiPo',
      batteryTypeLihvOption: 'LiHV',
      batteryTypeLiionOption: '三元锂',
      batteryTypeLfpOption: 'LFP'
    },
    en: {
      heading: 'Multirotor Performance Evaluation',
      legacyEntry: 'Legacy Version',
      aeroCoefLabel: 'Drag Coefficient',
      droneTitle: 'Airframe Overview',
      droneHint: 'Redraws with structure; click a part to jump to its input row',
      ovFrameLabel: 'Layout',
      ovEscLabel: 'Recommended ESC',
      ovRangeLabel: 'Total Thrust Range',
      curveTotalTitle: 'Total Thrust vs Throttle',
      curveSingleTitle: 'Single-Prop Thrust vs Throttle',
      curveTabTotal: 'Total',
      curveTabSingle: 'Single',
      curveHovLabel: 'Hover Throttle (after calc)',
      curveSrcLabel: 'Curve Source',
      curveMaxLabel: 'Full-Throttle Thrust',
      curveLockTitle: 'Curve Pending',
      curveLockHint: 'Select motor brand / model / propeller / cells first',
      curveSrcCsv: 'UAVProp-10K measured',
      curveSrcFormula: 'Analytical model',
      curveSrcDual: 'Measured + full-range fit',
      curveLegendMeasured: 'Measured',
      curveLegendFitted: 'Model fit',
      recTitle: 'Configuration suggestion',
      recCurrent: 'Current browser value',
      recRecommended: 'Recommended value',
      recUse: 'Use recommended',
      recKeep: 'Keep current',
      curveMotorsSuffix: ' motors',
      saveXml: 'Save XML',
      xmlHelp: 'How to Use XML',
      xmlHelpTitle: 'How to Use XML',
      xmlHelpBody: '<p>This XML file contains UAV dynamics model parameters and is loaded by CopterSim, the core simulation engine of the RflySim platform. Follow these steps:</p><ol><li>Download the RflySim platform from the <a href="download.html" target="_blank" rel="noopener">Download page</a>.</li><li>Copy the saved XML file to <code>[installation drive]:\\PX4PSP\\CopterSim\\external\\XML</code>.</li><li>Set the <code>DLLModel</code> parameter in the simulation launch script to the full XML filename. For example, if the saved name is <code>Antigravity_MT2814_KV770</code>, set <code>DLLModel</code> to <code>Antigravity_MT2814_KV770.xml</code>.</li><li>Run the simulation launch script again to use the saved XML model.</li></ol>',
      xmlHelpCloseLabel: 'Close XML instructions',
      xmlHelpConfirm: 'Got it',
      xmlNoResult: 'Please click Calculate first to obtain the control model, then export XML.',
      resultHeading: 'Evaluation Results',
      pageTitle: 'flyeval - Multirotor Performance Evaluation | Propulsion Evaluation | Flight Performance Evaluation',
      pageDescription: 'A performance evaluation page for selected multirotor propulsion combinations.',
      pageKeywords: 'flyeval,UAV,multicopter,multirotor,endurance evaluation,hover time,motor,propeller,ESC,battery',
      frame: 'Rotor Layout',
      frameTri: 'Trirotor',
      frameY6: 'Y6 coaxial hexacopter',
      frameQuad: 'Quadrotor',
      frameHexa: 'Hexacopter',
      frameX8: 'Coaxial octocopter',
      frameOcto: 'Octocopter',
      weightMode: 'Weight Type',
      weightMode0: 'All-up weight (all components)',
      weightMode1: 'Payload weight (excluding propulsion and frame)',
      weightMode2: 'Frame + payload weight (excluding propulsion)',
      weightLabel0: 'All-up Weight',
      weightLabel1: 'Payload Weight',
      weightLabel2: 'Frame + Payload Weight',
      estimatedWeightLabel0: 'Estimated All-up Weight',
      estimatedWeightLabel1: 'Estimated Payload Weight',
      estimatedWeightLabel2: 'Estimated Frame + Payload Weight',
      weightTitle0: 'All-up weight includes frame, propulsion system, battery and payload.',
      weightTitle1: 'Payload excludes propulsion and frame; frame/structure mass is estimated during calculation.',
      weightTitle2: 'Frame + payload excludes propulsion; motor, propeller, ESC and battery mass are added during calculation.',
      estimatingWeight: 'Estimating...',
      weightRangeHint: 'Suggested {min}–{max} kg',
      weightOutOfRange: 'Suggested {min}-{max}kg',
      frameHelp: 'Frame structure of the multirotor.',
      weightModeHelp: 'Select the meaning of the weight input; it will be converted to all-up weight for calculation.',
      estimatedWeightHelp: 'Suggested input range estimated from the current propulsion, battery and weight type.',
      frameSize: 'Frame Size',
      frameSizeHelp: 'Diameter of the motor outer circle; for a quadrotor, usually the distance between two opposite motors.',
      aeroShape: 'Aero Design',
      aeroShapeHelp: 'Empirical aerodynamic-shape level used to estimate body drag, maximum forward speed and range.',
      aeroShape0: 'excellent',
      aeroShape1: 'good',
      aeroShape2: 'medium',
      aeroShape3: 'poor',
      aeroShape4: 'very poor',
      aeroShapeCustom: 'custom',
      aeroCustomHelp: 'Drag coefficient: significantly affects max speed and flight distance. It is an approximate parameter fitted from drag/speed², Cd = D/V² (D is drag, V is flight speed); larger means more drag, typical range 1.8–3.0.',
      altitude: 'Flight Altitude',
      altitudeHelp: 'The planned flight altitude.',
      temperature: 'Air Temperature',
      temperatureHelp: 'Air temperature during flight.',
      auxCurrent: 'FCU & Accessory Current',
      auxCurrentHelp: 'Current drawn by FCU, receiver, gimbal and other low-power accessories. If a high-power onboard computer/board is also carried, add its draw from actual power (extra current = power ÷ voltage; e.g., OrinNX ~24W at 12V → ~2A). You can also enter the static current read from the FCU built-in current sensor before takeoff.',
      motorBrand: 'Motor Brand',
      motorBrandHelp: 'Select a motor brand.',
      motorModel: 'Motor Model',
      motorModelHelp: 'Select a motor model under the selected brand.',
      propModel: 'Propeller Model',
      propModelHelp: 'Select a propeller test combination matched with the motor model.',
      escModel: 'Recommended ESC',
      escModelHelp: 'Recommended ESC for the selected propulsion combination.',
      thrustRange: 'Estimated Thrust Range',
      thrustRangeHelp: 'Reference 50%-80% throttle total-thrust range for the current rotor layout.',
      batteryCells: 'Battery Cells',
      batteryCellsHelp: 'Battery series count available for the selected propulsion combination.',
      batteryType: 'Battery Type',
      batteryTypeHelp: 'Battery chemistry used by the supplemental battery voltage, energy density and resistance model.',
      batteryCapacity: 'Battery Capacity',
      batteryCapacityHelp: 'Nominal battery capacity in mAh.',
      batteryWeight: 'Battery Weight',
      batteryWeightHelp: 'Actual battery-pack mass; if empty, it is estimated from energy density.',
      calculate: 'Calculate',
      choose: 'Select',
      selectBrandFirst: 'Select motor brand first',
      selectModelFirst: 'Select motor model first',
      selectPropFirst: 'Select propeller model first',
      selectCellsFirst: 'Select battery cells first',
      loadingModels: 'Loading motor models...',
      loadingProps: 'Loading propeller models...',
      loadingCells: 'Loading battery cells...',
      chooseMotorModel: 'Select motor model',
      choosePropModel: 'Select propeller model',
      chooseCells: 'Select battery cells',
      dbError: 'Failed to read data',
      apiError: 'Cannot connect to endurance API',
      needBrand: 'Please select a motor brand.',
      needModel: 'Please select a motor model.',
      needProp: 'Please select a propeller model.',
      needCells: 'Please select battery cells.',
      needWeight: 'Please enter a valid weight.',
      needFrameSize: 'Please enter a valid frame size.',
      needAeroCustom: 'Please enter a valid aerodynamic drag coefficient.',
      needBatteryCapacity: 'Please enter a valid battery capacity.',
      needBatteryWeight: 'Battery weight can be empty; if filled, enter a valid weight.',
      calculating: 'Calculating...',
      calcFailed: 'Calculation failed',
      calcDone: 'Calculation completed.',
      calcRequestFailed: 'Calculation request failed.',
      thrustRangePlaceholder: 'Shown after propulsion is selected',
      legacyUiBtn: 'Legacy Algorithm',
      legacyUiBtnTitle: 'Builds on the book algorithm with parameter tuning and model identification for relatively more accurate results.',
      paperAlgoBtn: 'Book Algorithm',
      paperAlgoBtnTitle: "Pure derivation from the book/paper formulas, uncalibrated; results and model may deviate from reality, but most faithful to the book's full derivation.",
      thrustRangeLoading: 'Estimating...',
      thrustRangeUnitTitle: 'Single-unit thrust at 50% throttle: {range}kg',
      thrustSingleTitle: 'Single-unit thrust at 50% throttle: {value}kg',
      thrustRangeTotalTitle: 'Total thrust at 50%-80% throttle: {range}kg',
      batteryWeightPlaceholder: 'Estimate if empty',
      rHoverTime: 'Estimated Hover Time',
      rTotalCurrent: 'Total Hover Current',
      rMotorBrand: 'Motor Brand',
      rMotorModel: 'Motor Model',
      rPropModel: 'Propeller Model',
      rEsc: 'ESC Model',
      rBatteryType: 'Battery Type',
      rBatteryCapacity: 'Battery Capacity',
      rBatteryCells: 'Battery Cells',
      rBatteryVoltage: 'Nominal Battery Voltage',
      rWeightModeLabel: 'Weight Input Type',
      rImplicitFrameMass: 'Implicit Frame/Structure Mass',
      rTotalWeight: 'Calculated Total Weight',
      rPowerMass: 'Total Propulsion System Mass',
      rPowerComboMass: 'Motor + Prop + ESC Mass',
      rBatteryMass: 'Battery Mass',
      rBatteryCalcVoltage: 'Battery Calculation Voltage',
      rVoltageRatio: 'Voltage Mapping Ratio',
      rUsableRatio: 'Usable Capacity Ratio',
      rSingleCurrent: 'Single-motor Hover Current',
      rCurrentUsage: 'Current Usage',
      rThrustRatio: 'Thrust Margin',
      rHoverEff: 'Hover Efficiency',
      rHoverThrottle: 'Estimated Hover Throttle',
      manualInput: 'manual input',
      estimatedMass: 'estimated by energy density',
      weightModeLabel0: 'All-up weight (all components)',
      weightModeLabel1: 'Payload weight (excluding propulsion and frame)',
      weightModeLabel2: 'Frame + payload weight (excluding propulsion)',
      batteryTypeLipo: 'Standard LiPo',
      batteryTypeLipoOption: 'Standard LiPo',
      batteryTypeLihvOption: 'LiHV',
      batteryTypeLiionOption: 'Li-ion NMC',
      batteryTypeLfpOption: 'LFP'
    }
  };

  function currentLang() {
    return window.langDict && window.langDict.preLang === 'en' ? 'en' : 'zh';
  }

  function t(key) {
    var lang = currentLang();
    return (dict[lang] && dict[lang][key]) || dict.zh[key] || key;
  }

  var xmlHelpLastFocus = null;
  var xmlHelpBodyOverflow = '';

  function updateXmlHelpDialogText() {
    if (!$('#feXmlHelpDialog').length) return;
    $('#feXmlHelpTitle').text(t('xmlHelpTitle'));
    $('#feXmlHelpBody').html(t('xmlHelpBody'));
    $('#feXmlHelpClose').attr({
      'aria-label': t('xmlHelpCloseLabel'),
      title: t('xmlHelpCloseLabel')
    });
    $('#feXmlHelpConfirm').text(t('xmlHelpConfirm'));
  }

  function ensureXmlHelpDialog() {
    if ($('#feXmlHelpDialog').length) return;
    var css = ''+
      '.fe-xml-help-backdrop{position:fixed;inset:0;z-index:1100;display:none;align-items:center;justify-content:center;padding:20px;background:rgba(28,35,36,.58)}'+
      '.fe-xml-help-dialog{width:min(640px,100%);max-height:calc(100vh - 40px);overflow:auto;background:#fff;border:1px solid #d8e0df;border-radius:8px;box-shadow:0 18px 48px rgba(0,0,0,.22);color:#2a3234;font-family:"Microsoft YaHei",Arial,sans-serif}'+
      '.fe-xml-help-head{display:flex;align-items:center;gap:14px;padding:18px 20px 14px 22px;border-bottom:1px solid #e3e9e8}'+
      '.fe-xml-help-head h2{flex:1;margin:0;font-size:19px;line-height:1.4;font-weight:700;letter-spacing:0}'+
      '.fe-xml-help-close{width:34px;height:34px;flex:0 0 34px;padding:0;border:0;border-radius:6px;background:transparent;color:#526061;font:400 26px/32px Arial,sans-serif;cursor:pointer}'+
      '.fe-xml-help-close:hover{background:#edf3f2;color:#258f82}'+
      '.fe-xml-help-body{padding:18px 22px 8px;color:#3f4b4d;font-size:14px;line-height:1.8}'+
      '.fe-xml-help-body p{margin:0 0 12px}'+
      '.fe-xml-help-body ol{margin:0;padding-left:1.55em}'+
      '.fe-xml-help-body li{margin:0 0 10px;padding-left:4px;overflow-wrap:anywhere}'+
      '.fe-xml-help-body code{padding:2px 5px;border:1px solid #dce6e4;border-radius:4px;background:#f3f7f6;color:#245f58;font:600 13px/1.7 Consolas,"Microsoft YaHei",monospace;white-space:normal;overflow-wrap:anywhere}'+
      '.fe-xml-help-body a{color:#167b70;font-weight:600;text-decoration:underline;text-underline-offset:2px}'+
      '.fe-xml-help-actions{display:flex;justify-content:flex-end;padding:8px 22px 20px}'+
      '.fe-xml-help-actions button{min-width:92px;min-height:38px;padding:0 18px;border:1px solid #258f82;border-radius:6px;background:#258f82;color:#fff;font-size:14px;font-weight:600;cursor:pointer}'+
      '.fe-xml-help-dialog button:focus,.fe-xml-help-dialog a:focus{outline:2px solid rgba(37,143,130,.4);outline-offset:2px}'+
      '@media(max-width:520px){.fe-xml-help-backdrop{padding:12px}.fe-xml-help-dialog{max-height:calc(100vh - 24px)}.fe-xml-help-head{padding:15px 14px 12px 16px}.fe-xml-help-body{padding:15px 16px 6px}.fe-xml-help-actions{padding:8px 16px 16px}.fe-xml-help-actions button{width:100%}}';
    $('<style id="feXmlHelpStyle" type="text/css"></style>').text(css).appendTo('head');
    $('body').append(''+
      '<div class="fe-xml-help-backdrop" id="feXmlHelpDialog" aria-hidden="true">'+
        '<div class="fe-xml-help-dialog" role="dialog" aria-modal="true" aria-labelledby="feXmlHelpTitle">'+
          '<div class="fe-xml-help-head"><h2 id="feXmlHelpTitle"></h2><button type="button" class="fe-xml-help-close" id="feXmlHelpClose"><span aria-hidden="true">&times;</span></button></div>'+
          '<div class="fe-xml-help-body" id="feXmlHelpBody"></div>'+
          '<div class="fe-xml-help-actions"><button type="button" id="feXmlHelpConfirm"></button></div>'+
        '</div>'+
      '</div>');
    $('#feXmlHelpClose,#feXmlHelpConfirm').on('click', closeXmlHelpDialog);
    $('#feXmlHelpDialog').on('click', function(event) {
      if (event.target === this) closeXmlHelpDialog();
    });
    $(document).on('keydown.feXmlHelp', function(event) {
      var $dialog = $('#feXmlHelpDialog');
      if (!$dialog.is(':visible')) return;
      if (event.keyCode === 27) {
        event.preventDefault();
        closeXmlHelpDialog();
        return;
      }
      if (event.keyCode !== 9) return;
      var $focusable = $dialog.find('a[href],button:not(:disabled)').filter(':visible');
      if (!$focusable.length) return;
      var first = $focusable[0];
      var last = $focusable[$focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    });
  }

  function showXmlHelpDialog() {
    ensureXmlHelpDialog();
    updateXmlHelpDialogText();
    xmlHelpLastFocus = document.activeElement;
    xmlHelpBodyOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    $('#feXmlHelpDialog').css('display', 'flex').attr('aria-hidden', 'false');
    window.setTimeout(function() { $('#feXmlHelpClose').focus(); }, 0);
  }

  function closeXmlHelpDialog() {
    var $dialog = $('#feXmlHelpDialog');
    if (!$dialog.is(':visible')) return;
    $dialog.hide().attr('aria-hidden', 'true');
    document.body.style.overflow = xmlHelpBodyOverflow;
    if (xmlHelpLastFocus && document.documentElement.contains(xmlHelpLastFocus)) {
      xmlHelpLastFocus.focus();
    }
    xmlHelpLastFocus = null;
  }

  function applyHelpText() {
    // 仅保留「气动阻力系数」与「飞控&附件电流」两个字段的悬浮提示，其余字段暂不显示
    $('#aeroCoefShow, [data-i18n="aeroCoefLabel"]').attr('title', t('aeroCustomHelp'));
    $('#auxCurrent, [data-i18n="auxCurrent"]').attr('title', t('auxCurrentHelp'));
  }

  var estimatedRange = null;
  var estimateTimer = null;
  var estimateSeq = 0;
  var thrustTimer = null;
  var thrustSeq = 0;
  var browserInputStorageKey = 'fe_eval_browser_inputs_v1';
  var recommendationPromptedKeys = {};
  var recommendationDialogData = null;

  function persistBrowserInputs() {
    try {
      if (!window.localStorage) return;
      window.localStorage.setItem(browserInputStorageKey, JSON.stringify({
        frame_size_mm: getNumber('#frameSize', 0),
        weight_value: getNumber('#weightValue', 0),
        weight_mode: String($('#weightMode').val() || '0')
      }));
    } catch (e) {}
  }

  function restoreBrowserInputs() {
    try {
      if (!window.localStorage) return;
      var raw = window.localStorage.getItem(browserInputStorageKey);
      if (!raw) return;
      var saved = JSON.parse(raw);
      if (saved.frame_size_mm > 0) $('#frameSize').val(saved.frame_size_mm);
      if (String(saved.weight_mode) === String($('#weightMode').val()) && saved.weight_value > 0) {
        $('#weightValue').val(saved.weight_value);
      }
    } catch (e) {}
  }

  function recommendationConfigKey() {
    var values = [
      $('#frameSelect').val(), $('#weightMode').val(), $('#motorBrand').val(),
      $('#motorModel').val(), $('#propModel').val(), $('#voltageSelect').val()
    ];
    for (var i = 0; i < values.length; i++) {
      if (values[i] === undefined || values[i] === null || values[i] === '') return '';
    }
    return values.join('|');
  }

  function ensureRecommendationDialog() {
    if ($('#feRecommendationDialog').length) return;
    var css = ''+
      '.fe-rec-backdrop{position:fixed;inset:0;z-index:1000;display:none;align-items:center;justify-content:center;padding:20px;background:rgba(28,35,36,.56)}'+
      '.fe-rec-dialog{width:min(480px,100%);max-height:calc(100vh - 40px);overflow:auto;background:#fff;border:1px solid #d8e0df;border-radius:8px;box-shadow:0 18px 48px rgba(0,0,0,.22);color:#2a3234;font-family:"Microsoft YaHei",Arial,sans-serif}'+
      '.fe-rec-head{padding:20px 22px 14px;border-bottom:1px solid #e3e9e8}'+
      '.fe-rec-head h2{margin:0;font-size:19px;line-height:1.4;font-weight:700;letter-spacing:0}'+
      '.fe-rec-grid{display:grid;grid-template-columns:minmax(86px,1fr) minmax(105px,1.15fr) minmax(105px,1.15fr);align-items:center;padding:8px 22px 4px}'+
      '.fe-rec-grid>div{min-width:0;padding:10px 7px;border-bottom:1px solid #edf1f0;overflow-wrap:anywhere}'+
      '.fe-rec-col{font-size:12px;color:#7b8687;font-weight:600}'+
      '.fe-rec-label{font-size:13px;color:#526061;font-weight:600}'+
      '.fe-rec-value{font:600 15px/1.4 Consolas,"Microsoft YaHei",sans-serif;color:#2a3234}'+
      '.fe-rec-value.recommended{color:#258f82}'+
      '.fe-rec-actions{display:flex;justify-content:flex-end;gap:10px;padding:16px 22px 20px}'+
      '.fe-rec-actions button{min-height:38px;padding:0 16px;border-radius:6px;border:1px solid #b9c7c5;background:#fff;color:#354143;font-size:14px;font-weight:600;cursor:pointer}'+
      '.fe-rec-actions .primary{border-color:#258f82;background:#258f82;color:#fff}'+
      '.fe-rec-actions button:focus{outline:2px solid rgba(37,143,130,.35);outline-offset:2px}'+
      '@media(max-width:520px){.fe-rec-backdrop{padding:12px}.fe-rec-head{padding:17px 16px 12px}.fe-rec-grid{grid-template-columns:minmax(74px,.85fr) minmax(88px,1fr) minmax(88px,1fr);padding:6px 10px 2px}.fe-rec-grid>div{padding:9px 5px}.fe-rec-actions{padding:14px 16px 17px;flex-direction:column-reverse}.fe-rec-actions button{width:100%}}';
    $('<style id="feRecommendationStyle" type="text/css"></style>').text(css).appendTo('head');
    $('body').append(''+
      '<div class="fe-rec-backdrop" id="feRecommendationDialog">'+
        '<div class="fe-rec-dialog" role="dialog" aria-modal="true" aria-labelledby="feRecTitle">'+
          '<div class="fe-rec-head"><h2 id="feRecTitle"></h2></div>'+
          '<div class="fe-rec-grid">'+
            '<div></div><div class="fe-rec-col" id="feRecCurrentLabel"></div><div class="fe-rec-col" id="feRecRecommendedLabel"></div>'+
            '<div class="fe-rec-label" id="feRecFrameLabel"></div><div class="fe-rec-value" id="feRecFrameCurrent"></div><div class="fe-rec-value recommended" id="feRecFrameRecommended"></div>'+
            '<div class="fe-rec-label" id="feRecWeightLabel"></div><div class="fe-rec-value" id="feRecWeightCurrent"></div><div class="fe-rec-value recommended" id="feRecWeightRecommended"></div>'+
          '</div>'+
          '<div class="fe-rec-actions"><button type="button" id="feRecKeep"></button><button type="button" class="primary" id="feRecUse"></button></div>'+
        '</div>'+
      '</div>');
    $('#feRecKeep').on('click', function() { closeRecommendationDialog(false); });
    $('#feRecUse').on('click', function() { closeRecommendationDialog(true); });
    $(document).on('keydown.feRecommendation', function(event) {
      if (event.keyCode === 27 && $('#feRecommendationDialog').is(':visible')) closeRecommendationDialog(false);
    });
  }

  function closeRecommendationDialog(useRecommended) {
    if (!recommendationDialogData) return;
    if (useRecommended) {
      $('#frameSize').val(recommendationDialogData.frameRecommended);
      $('#weightValue').val(recommendationDialogData.weightRecommended);
    }
    persistBrowserInputs();
    $('#feRecommendationDialog').hide();
    $('body').css('overflow', '');
    recommendationDialogData = null;
    validateWeightAgainstEstimate();
    if (typeof ee2DrawDrone === 'function') ee2DrawDrone();
    if (typeof ee2ScheduleCurve === 'function') ee2ScheduleCurve();
    if (typeof ee2SyncReads === 'function') ee2SyncReads();
  }

  function showRecommendationDialog(range) {
    var key = recommendationConfigKey();
    var frameRecommended = parseFloat(range.recommended_frame_mm);
    var weightRecommended = parseFloat(range.recommend_kg);
    if (!key || recommendationPromptedKeys[key] || !(frameRecommended > 0) || !(weightRecommended > 0)) return;
    recommendationPromptedKeys[key] = true;
    ensureRecommendationDialog();
    recommendationDialogData = {
      frameRecommended: Math.round(frameRecommended),
      weightRecommended: weightRecommended
    };
    $('#feRecTitle').text(t('recTitle'));
    $('#feRecCurrentLabel').text(t('recCurrent'));
    $('#feRecRecommendedLabel').text(t('recRecommended'));
    $('#feRecFrameLabel').text(t('frameSize'));
    $('#feRecWeightLabel').text($('#weightLabel').text() || t('weightLabel0'));
    $('#feRecFrameCurrent').text((getNumber('#frameSize', 0) || 0) + ' mm');
    $('#feRecFrameRecommended').text(recommendationDialogData.frameRecommended + ' mm');
    $('#feRecWeightCurrent').text((getNumber('#weightValue', 0) || 0) + ' kg');
    $('#feRecWeightRecommended').text(recommendationDialogData.weightRecommended.toFixed(1) + ' kg');
    $('#feRecKeep').text(t('recKeep'));
    $('#feRecUse').text(t('recUse'));
    $('body').css('overflow', 'hidden');
    $('#feRecommendationDialog').css('display', 'flex');
    window.setTimeout(function() { $('#feRecUse').focus(); }, 0);
  }

  function localizeBackendText(text) {
    if (text === 'partial_curve_estimated') {
      return currentLang() === 'en'
        ? 'Some performance points are estimated because this combination does not have a complete test curve.'
        : '部分性能点缺少完整测试曲线，相关结果为估算值。';
    }
    if (currentLang() !== 'en' || typeof text !== 'string') {
      return text;
    }
    var map = {
      '普通 LiPo': 'Standard LiPo',
      '三元锂': 'Li-ion NMC',
      '手动输入': t('manualInput'),
      '按能量密度估算': t('estimatedMass'),
      '整机重量（含全部部件）': t('weightModeLabel0'),
      '负载重量（不含动力系统和机架）': t('weightModeLabel1'),
      '机架+负载重量（不含动力系统）': t('weightModeLabel2'),
      'Unknown action': 'Unknown action',
      '没有找到对应的动力组合。': 'No matching propulsion combination was found.',
      '请输入有效的重量和电池容量。': 'Please enter a valid weight and battery capacity.',
      '电池重量可以不填；如果填写，请输入有效重量。': t('needBatteryWeight'),
      '该组合无法计算有效悬停电流。': 'This combination cannot produce a valid hover-current estimate.',
      '推力余量低于 1.2，建议减重或更换更大推力组合。': 'Thrust margin is below 1.2. Reduce weight or choose a higher-thrust combination.',
      '单电机悬停电流超过最大电流的 80%，电流余量偏低。': 'Single-motor hover current exceeds 80% of max current, so current margin is low.',
      '估算悬停油门超过 80%，油门余量偏低，建议减重或更换更大推力组合。': 'Estimated hover throttle exceeds 80%, so throttle margin is low. Reduce weight or choose a higher-thrust combination.',
      '负载重量模式会自动估算机架和结构重量，并合并动力系统和电池重量得到整机重量。': 'Payload mode estimates frame/structure mass and combines propulsion and battery mass to obtain all-up weight.',
      '整机重量小于或接近估算动力系统总重，输入重量可能不完整。': 'All-up weight is less than or close to estimated propulsion-system mass; the input weight may be incomplete.',
      '当前电池类型会按单芯电压折算动力测试结果，最大推力、悬停电流和续航为等效估算。': 'The selected battery type scales propulsion test results by cell voltage; max thrust, hover current and endurance are equivalent estimates.',
      '转速、扭矩和油门按已有测试曲线插值计算。': 'RPM, torque and throttle are interpolated from available test curves.',
      '部分动力曲线缺少对应测试点，转速、扭矩和油门结果为估算值。': 'Some propulsion curves lack matching test points, so RPM, torque and throttle are estimated.'
    };
    if (map[text]) {
      return map[text];
    }
    return text.replace(/^未填写电池重量，系统按\s*(.+?)\s*约\s*([0-9.]+)Wh\/kg\s*估算电池重量。$/, function(_, label, density) {
      return 'Battery weight is empty; the system estimates battery mass using ' + localizeBackendText(label) + ' at about ' + density + ' Wh/kg.';
    });
  }

  function applyI18n() {
    $('[data-i18n]').each(function() {
      var key = $(this).attr('data-i18n');
      $(this).text(t(key));
    });
    $(document).attr('title', t('pageTitle'));
    $('meta[name="description"]').attr('content', t('pageDescription'));
    $('meta[name="keywords"]').attr('content', t('pageKeywords'));
    $('#batteryWeight').attr('placeholder', t('batteryWeightPlaceholder'));
    $('#thrustRange').attr('placeholder', t('thrustRangePlaceholder'));
    $('[data-i18n="legacyUiBtn"]').attr('title', t('legacyUiBtnTitle'));
    $('[data-i18n="paperAlgoBtn"]').attr('title', t('paperAlgoBtnTitle'));
    updateXmlHelpDialogText();
    applyHelpText();
    updateWeightMode();
    updateAeroCustom();
    applyMathLabelBreaks();
    window.setTimeout(function() {
      $('#motorBrand option[value=""]').text(t('choose'));
      if (!$('#motorBrand').val()) {
        resetSelect($('#motorModel'), t('selectBrandFirst'));
        resetSelect($('#propModel'), t('selectBrandFirst'));
        resetSelect($('#voltageSelect'), t('selectBrandFirst'));
        resetEsc(t('selectBrandFirst'));
      }
    }, 0);
  }

  function applyMathLabelBreaks() {
    return; /* E2 改版：控制模型区改为紧凑两列布局，参数名不再替换为长解释文（解释保留在 dict 供 title 提示用） */
    var isEn = typeof langDict !== 'undefined' && langDict.preLang === 'en';
    var labels = isEn ? {
      outCtText: 'Propeller Integrated Thrust Coef.<br />Thrust (N) / Speed&sup2; (rad/s), i.e. (C<sub>t</sub>=T<sub>p</sub>/&#969;&sup2;)',
      outCmText: 'Propeller Integrated Moment Coef.<br />Moment (N.m) / Speed&sup2; (rad/s), i.e. (C<sub>m</sub>=M<sub>p</sub>/&#969;&sup2;)',
      outCRText: 'Motor Curve: Throttle &sigma; (0~1)<br />to Motor Steady Speed &#969;<sub>ss</sub> (rad/s)',
      outCdText: 'Air-Drag Coef.<br />Drag (N) / Fly-Speed&sup2; (m/s), i.e. (C<sub>d</sub>=D/V&sup2;)',
      outCMdText: 'Air-Torque Coef.<br />Torque (N.m) / Rotation-Speed&sup2; (rad/s), i.e. (C<sub>dm</sub>=M/w&sup2;)'
    } : {
      outCtText: '单桨综合拉力系数,拉力(N)除以<br />转速&sup2;(rad/s),即(C<sub>t</sub>=T<sub>p</sub>/&#969;&sup2;)',
      outCmText: '单桨综合力矩系数,力矩(N.m)除以<br />转速&sup2;(rad/s),即(C<sub>m</sub>=M<sub>p</sub>/&#969;&sup2;)',
      outCRText: '电机曲线：输入油门量&sigma; (0~1)到电机<br />稳态转速&#969;<sub>ss</sub> (rad/s)',
      outCdText: '机身阻力系数，阻力(N)除以<br />飞行速度&sup2;(m/s)，即(C<sub>d</sub>=D/V&sup2;)',
      outCMdText: '机身阻尼力矩系数，力矩(N)除以<br />转速&sup2;(rad/s)，即(C<sub>dm</sub>=M/w&sup2;)'
    };
    $.each(labels, function(id, html) {
      $('#' + id).html('<span class="eval-math-label">' + html + '</span>');
    });
  }

  function setMessage(text) {
    $('#evalMessage').text(text || '');
  }

  function renderMessageList($target, items) {
    if (items && items.length) {
      $target.html(items.map(function(item) {
        return '<div>' + localizeBackendText(item) + '</div>';
      }).join('')).show();
    } else {
      $target.empty().hide();
    }
  }

  function fillSelect($select, values, placeholder, formatter, ranges) {
    $select.empty();
    $select.append($('<option/>').attr('value', '').text(placeholder || t('choose')));
    $.each(values || [], function(_, value) {
      var $option = $('<option/>').attr('value', value).text(formatter ? formatter(value) : value);
      if (ranges && ranges[value]) {
        $option.attr('title', formatSingleThrustTitle(ranges[value]));
      }
      $select.append($option);
    });
    $select.prop('disabled', false);
    updateSelectTitle($select);
  }

  function resetSelect($select, placeholder) {
    $select.empty().append($('<option/>').attr('value', '').text(placeholder || t('choose'))).prop('disabled', true).attr('title', placeholder || '');
  }

  function resetEsc(placeholder) {
    $('#escModel').val('').attr('placeholder', placeholder || '');
  }

  function updateSelectTitle($select) {
    var title = $select.find('option:selected').attr('title') || '';
    if (title) {
      $select.attr('title', title);
    } else {
      $select.removeAttr('title');
    }
  }

  function resetThrustRange(placeholder) {
    $('#thrustRange').val('').attr('placeholder', placeholder || t('thrustRangePlaceholder')).attr('title', t('thrustRangeHelp'));
  }

  function formatRangeText(min, max) {
    if (typeof min !== 'number' || typeof max !== 'number') {
      return '';
    }
    return min.toFixed(2).replace(/\.?0+$/, '') + '-' + max.toFixed(2).replace(/\.?0+$/, '');
  }

  function formatSingleThrustTitle(range) {
    if (!range || typeof range.min_kg !== 'number' || typeof range.max_kg !== 'number') {
      return '';
    }
    if (Math.abs(range.min_kg - range.max_kg) < 0.005) {
      return t('thrustSingleTitle').replace('{value}', formatRangeText(range.min_kg, range.min_kg).split('-')[0]);
    }
    return t('thrustRangeUnitTitle').replace('{range}', formatRangeText(range.min_kg, range.max_kg));
  }

  function formatTotalThrustTitle(range) {
    var text = range && typeof range.min_kg === 'number' && typeof range.max_kg === 'number'
      ? formatRangeText(range.min_kg, range.max_kg)
      : '';
    return text ? t('thrustRangeTotalTitle').replace('{range}', text) : t('thrustRangeHelp');
  }

  function currentRangeLabel() {
    var mode = $('#weightMode').val();
    if (mode === '1') {
      return t('estimatedWeightLabel1');
    }
    if (mode === '2') {
      return t('estimatedWeightLabel2');
    }
    return t('estimatedWeightLabel0');
  }

  function formatEstimatedRangeHint(range) {
    // 数值简洁化：≥100 取整，否则保留 1 位小数（避免 22.62、244.2 这类噪声）
    function fmt(v) {
      if (typeof v !== 'number') { return ''; }
      var n = v >= 100 ? Math.round(v) : Math.round(v * 10) / 10;
      return String(n);
    }
    return t('weightRangeHint').replace('{min}', fmt(range.min_kg)).replace('{max}', fmt(range.max_kg));
  }

  function resetEstimatedRange() {
    estimatedRange = null;
    $('#weightValue').removeClass('eval-input-warning');
    $('#weightRangeHint').removeClass('warn').text('');
  }

  function requiredForEstimateReady() {
    return !!($('#motorBrand').val() && $('#motorModel').val() && $('#propModel').val() && $('#voltageSelect').val() && getNumber('#batteryCapacity', 0) > 0);
  }

  function buildRequestData(action) {
    return {
      action: action,
      frame: $('#frameSelect').val(),
      weight_mode: $('#weightMode').val(),
      weight: getNumber('#weightValue', 1.5),
      frame_size_mm: getNumber('#frameSize', 0),
      aero_shape: $('#aeroShape').val(),
      aero_custom: $('#aeroCustom').val(),
      altitude: getNumber('#altitude', 0),
      temperature: getNumber('#temperature', 25),
      aux_current: getNumber('#auxCurrent', 0.6),
      battery_capacity: getNumber('#batteryCapacity', 5000),
      battery_type: $('#batteryType').val(),
      battery_weight: $('#batteryWeight').val(),
      usable_ratio: $('#usableRatio').val(),
      brand: $('#motorBrand').val(),
      model: $('#motorModel').val(),
      voltage: $('#voltageSelect').val(),
      prop: $('#propModel').val()
    };
  }

  function validateWeightAgainstEstimate() {
    if (!estimatedRange) {
      $('#weightValue').removeClass('eval-input-warning');
      $('#weightRangeHint').removeClass('warn').text('');
      return;
    }
    var min = estimatedRange.min_kg;
    var max = estimatedRange.max_kg;
    var value = getNumber('#weightValue', NaN);
    var rangeText = formatEstimatedRangeHint(estimatedRange);
    if (isNaN(value) || value < min || value > max) {
      $('#weightValue').addClass('eval-input-warning');
      $('#weightRangeHint').addClass('warn').text(rangeText);
    } else {
      $('#weightValue').removeClass('eval-input-warning');
      $('#weightRangeHint').removeClass('warn').text(rangeText);
    }
  }

  function refreshEstimatedRange() {
    if (!requiredForEstimateReady()) {
      resetEstimatedRange();
      return;
    }
    var seq = ++estimateSeq;
    $('#weightRangeHint').removeClass('warn').text(t('estimatingWeight'));
    $.ajax({
      url: api,
      type: 'POST',
      dataType: 'json',
      data: buildRequestData('estimate_range')
    }).done(function(resp) {
      if (seq !== estimateSeq) {
        return;
      }
      if (!resp || !resp.success || !resp.range) {
        resetEstimatedRange();
        return;
      }
      estimatedRange = resp.range;
      showRecommendationDialog(estimatedRange);
      validateWeightAgainstEstimate();
    }).fail(function() {
      if (seq === estimateSeq) {
        resetEstimatedRange();
      }
    });
  }

  function scheduleEstimatedRange() {
    window.clearTimeout(estimateTimer);
    estimateTimer = window.setTimeout(refreshEstimatedRange, 260);
  }

  function requiredForThrustRangeReady() {
    return !!($('#motorBrand').val() && $('#motorModel').val() && $('#propModel').val() && $('#voltageSelect').val());
  }

  function refreshThrustRange() {
    if (!requiredForThrustRangeReady()) {
      resetThrustRange();
      return;
    }
    var seq = ++thrustSeq;
    $('#thrustRange').val(t('thrustRangeLoading'));
    $.ajax({
      url: api,
      type: 'POST',
      dataType: 'json',
      data: buildRequestData('thrust_range')
    }).done(function(resp) {
      if (seq !== thrustSeq) {
        return;
      }
      if (!resp || !resp.success || !resp.range) {
        resetThrustRange();
        return;
      }
      var rangeText = formatRangeText(resp.range.min_kg, resp.range.max_kg);
      $('#thrustRange').val(rangeText).attr('title', formatTotalThrustTitle(resp.range));
    }).fail(function() {
      if (seq === thrustSeq) {
        resetThrustRange();
      }
    });
  }

  function scheduleThrustRange() {
    window.clearTimeout(thrustTimer);
    thrustTimer = window.setTimeout(refreshThrustRange, 220);
  }

  function getNumber(id, fallback) {
    var value = parseFloat($(id).val());
    return isNaN(value) ? fallback : value;
  }

  function loadMeta() {
    $.getJSON(api, { action: 'meta' }).done(function(resp) {
      if (!resp || !resp.success) {
        setMessage(resp && resp.message ? localizeBackendText(resp.message) : t('dbError'));
        return;
      }
      fillSelect($('#motorBrand'), resp.brands || [], t('choose'));
      resetSelect($('#motorModel'), t('selectBrandFirst'));
      resetSelect($('#propModel'), t('selectBrandFirst'));
      resetSelect($('#voltageSelect'), t('selectBrandFirst'));
      resetEsc(t('selectBrandFirst'));
      resetThrustRange();
    }).fail(function() {
      setMessage(t('apiError'));
    });
  }

  function loadModels() {
    var brand = $('#motorBrand').val();
    resetSelect($('#motorModel'), t('selectBrandFirst'));
    resetSelect($('#propModel'), t('selectBrandFirst'));
    resetSelect($('#voltageSelect'), t('selectBrandFirst'));
    resetEsc(t('selectBrandFirst'));
    resetThrustRange();
    resetEstimatedRange();
    if (!brand) {
      return;
    }
    resetSelect($('#motorModel'), t('loadingModels'));
    resetSelect($('#propModel'), t('selectModelFirst'));
    resetSelect($('#voltageSelect'), t('selectModelFirst'));
    resetEsc(t('selectModelFirst'));
    $.getJSON(api, { action: 'models', brand: brand }).done(function(resp) {
      if (resp && resp.success) {
        fillSelect($('#motorModel'), resp.models || [], t('chooseMotorModel'), null, resp.ranges || {});
      }
    });
  }

  function loadProps() {
    var brand = $('#motorBrand').val();
    var model = $('#motorModel').val();
    resetSelect($('#propModel'), t('selectModelFirst'));
    resetSelect($('#voltageSelect'), t('selectModelFirst'));
    resetEsc(t('selectModelFirst'));
    resetThrustRange();
    resetEstimatedRange();
    if (!brand || !model) {
      return;
    }
    resetSelect($('#propModel'), t('loadingProps'));
    resetSelect($('#voltageSelect'), t('selectPropFirst'));
    resetEsc(t('selectPropFirst'));
    $.getJSON(api, { action: 'props', brand: brand, model: model }).done(function(resp) {
      if (resp && resp.success) {
        fillSelect($('#propModel'), resp.props || [], t('choosePropModel'), null, resp.ranges || {});
      }
    });
  }

  function loadVoltages() {
    var brand = $('#motorBrand').val();
    var model = $('#motorModel').val();
    var prop = $('#propModel').val();
    resetSelect($('#voltageSelect'), t('selectPropFirst'));
    resetEsc(t('selectPropFirst'));
    resetThrustRange();
    resetEstimatedRange();
    if (!brand || !model || !prop) {
      return;
    }
    resetSelect($('#voltageSelect'), t('loadingCells'));
    resetEsc(t('selectCellsFirst'));
    $.getJSON(api, { action: 'voltages', brand: brand, model: model, prop: prop }).done(function(resp) {
      if (resp && resp.success) {
        var values = (resp.voltages || []).sort(function(a, b) {
          return parseFloat(a) - parseFloat(b);
        });
        fillSelect($('#voltageSelect'), values, t('chooseCells'), function(value) {
          return value + 'S';
        }, resp.ranges || {});
      }
    });
  }

  function loadEsc() {
    var data = {
      action: 'esc',
      brand: $('#motorBrand').val(),
      model: $('#motorModel').val(),
      voltage: $('#voltageSelect').val(),
      prop: $('#propModel').val()
    };
    resetEsc(t('selectCellsFirst'));
    resetThrustRange();
    resetEstimatedRange();
    if (!data.brand || !data.model || !data.voltage || !data.prop) {
      return;
    }
    $.getJSON(api, data).done(function(resp) {
      if (resp && resp.success) {
        $('#escModel').val(resp.esc || '');
        scheduleThrustRange();
        scheduleEstimatedRange();
      }
    });
  }

  function updateWeightMode() {
    var mode = $('#weightMode').val();
    if (mode === '0') {
      $('#weightLabel').text(t('weightLabel0'));
    } else if (mode === '1') {
      $('#weightLabel').text(t('weightLabel1'));
    } else {
      $('#weightLabel').text(t('weightLabel2'));
    }
    validateWeightAgainstEstimate();
  }

  function updateAeroCustom() {
    var custom = $('#aeroShape').val() === 'custom';
    $('.eval-aero-field').toggleClass('custom-active', custom);
    $('#aeroCoefShow, [data-i18n="aeroCoefLabel"]').attr('title', t('aeroCustomHelp'));
  }

  function updateFramePic() {
    $('#framePic').attr('src', 'images/frame/' + $('#frameSelect').val() + '.png');
  }

  function validateBeforeCalc() {
    if (!$('#motorBrand').val()) return t('needBrand');
    if (!$('#motorModel').val()) return t('needModel');
    if (!$('#propModel').val()) return t('needProp');
    if (!$('#voltageSelect').val()) return t('needCells');
    if (getNumber('#weightValue', 0) <= 0) return t('needWeight');
    if (getNumber('#frameSize', 0) <= 0) return t('needFrameSize');
    if ($('#aeroShape').val() === 'custom' && getNumber('#aeroCustom', 0) <= 0) return t('needAeroCustom');
    if (getNumber('#batteryCapacity', 0) <= 0) return t('needBatteryCapacity');
    if ($('#batteryWeight').val() !== '' && getNumber('#batteryWeight', 0) <= 0) return t('needBatteryWeight');
    return '';
  }

  function setText(id, value) {
    $('#' + id).text(value === null || typeof value === 'undefined' || value === '' ? '-' : value);
  }

  function setBar(id, pct) {
    var value = parseFloat(pct);
    if (isNaN(value)) {
      value = 0;
    }
    value = Math.max(0, Math.min(100, value));
    $('#' + id).css('width', value + '%'); /* E2 改版：进度条改为百分比宽度 */
  }

  function setResult(result) {
    var basic = result.basic_info || {};
    var hover = result.hover_perf || {};
    var maxPerf = result.max_perf || {};
    var overall = result.overall_perf || {};
    var model = result.math_model || {};

    setText('outHoverTime', basic.hover_time_min);
    setText('outLoadWeight', basic.remaining_load_kg);
    setText('outFlyAlt', basic.max_altitude_km);
    setText('outFlyRange', basic.range_km);
    setText('outForSpeed', basic.max_speed_ms);
    setBar('outHoverTimeBar', basic.hover_time_bar_pct);
    setBar('outLoadWeightBar', basic.remaining_load_bar_pct);
    setBar('outFlyAltBar', basic.max_altitude_bar_pct);
    setBar('outFlyRangeBar', basic.range_bar_pct);
    setBar('outForSpeedBar', basic.max_speed_bar_pct);

    setText('outHovTime', hover.time_min);
    setText('outHovThrPerc', hover.throttle_pct);
    setText('outHovMotCur', hover.motor_current_a);
    setText('outHovMotRPM', hover.motor_rpm);
    setText('outHovMotPwr', hover.motor_power_w);
    setText('outHovBattVol', hover.battery_voltage_v);
    setText('outHovBattCur', hover.battery_current_a);
    setText('outHovEff', hover.efficiency_pct);

    setText('outMaxTime', maxPerf.time_min);
    setText('outMaxLift', maxPerf.lift_n);
    setText('outMaxMotCur', maxPerf.motor_current_a);
    setText('outMaxMotRPM', maxPerf.motor_rpm);
    setText('outMaxMotPwr', maxPerf.motor_power_w);
    setText('outMaxBattVol', maxPerf.battery_voltage_v);
    setText('outMaxBattCur', maxPerf.battery_current_a);
    setText('outMaxEff', maxPerf.efficiency_pct);

    setText('outTotGenFly', overall.normal_time_min);
    setText('outTotWeight', overall.total_weight_kg);
    setText('outTotRemLoad', overall.remaining_load_kg);
    setText('outTotMaxAlt', overall.max_altitude_km);
    setText('outTotMaxTilt', overall.max_tilt_deg);
    setText('outTotMaxSpeed', overall.max_speed_ms);
    setText('outTotMaxRang', overall.range_km);
    setText('outTotWindResi', overall.wind_level);

    setText('outTotMass', model.mass_kg);
    setText('outG', model.g);
    setText('outInMatJxx', model.jxx);
    setText('outInMatJyy', model.jyy);
    setText('outInMatJzz', model.jzz);
    setText('outdMc', model.d_m);
    setText('outCt', model.ct);
    setText('outCm', model.cm);
    setText('outCR', model.cr);
    setText('outWb', model.wb);
    setText('outJm', model.jm);
    setText('outTm', model.tm);
    setText('outCd', model.cd);
    setText('outCMd', model.cmd);

    renderMessageList($('#evalSafetyWarnings'), result.safety_warnings || []);
    renderMessageList($('#evalWarnings'), result.notices || []);
  }

  function calculate() {
    var error = validateBeforeCalc();
    if (error) {
      setMessage(error);
      renderMessageList($('#evalSafetyWarnings'), []);
      return;
    }
    setMessage(t('calculating'));
    renderMessageList($('#evalSafetyWarnings'), []);
    $('#evalWarnings').empty();
    $.ajax({
      url: api,
      type: 'POST',
      dataType: 'json',
      data: buildRequestData('calculate')
    }).done(function(resp) {
      if (!resp || !resp.success) {
        setMessage(resp && resp.message ? localizeBackendText(resp.message) : t('calcFailed'));
        renderMessageList($('#evalSafetyWarnings'), []);
        return;
      }
      setMessage(t('calcDone'));
      setResult(resp.result);
      if (typeof ee2OnCalculated === 'function') { ee2OnCalculated(resp.result); }
    }).fail(function() {
      setMessage(t('calcRequestFailed'));
    });
  }

  /* ===== 模型参数：解析设计页跳转带来的 URL 参数，逐级填充级联下拉并触发计算 ===== */
  function eeParseQuery() {
    var o = {}, s = (window.location.search || '').replace(/^\?/, '');
    if (!s) { return o; }
    var pairs = s.split('&');
    for (var i = 0; i < pairs.length; i++) {
      var p = pairs[i].split('=');
      o[decodeURIComponent(p[0])] = decodeURIComponent((p[1] || '').replace(/\+/g, ' '));
    }
    return o;
  }
  function eeWaitOption($sel, value, cb, tries) {
    tries = tries || 0;
    if (value === undefined || value === null || value === '') { cb(false); return; }
    var found = false;
    $sel.find('option').each(function() {
      if (String($(this).val()) === String(value)) { found = true; return false; }
    });
    if (found) { cb(true); return; }
    if (tries > 60) { cb(false); return; } // 约 9 秒超时，放弃该级
    setTimeout(function() { eeWaitOption($sel, value, cb, tries + 1); }, 150);
  }
  function eeAutofillFromUrl() {
    var q = eeParseQuery();
    if (q.ef !== '1') { return; }
    var importedWeight = parseFloat(q.weight);
    var importedFrameSize = parseFloat(q.framesize);
    if (!(isFinite(importedWeight) && importedWeight > 0)) { importedWeight = null; }
    if (!(isFinite(importedFrameSize) && importedFrameSize > 0)) { importedFrameSize = null; }
    function restoreImportedAirframe() {
      if (importedWeight !== null) { $('#weightValue').val(importedWeight); }
      if (importedFrameSize !== null) { $('#frameSize').val(importedFrameSize); }
    }
    // 静态字段先填（不依赖级联）
    if (q.frame) { $('#frameSelect').val(q.frame).trigger('change'); }
    if (q.wmode !== undefined && q.wmode !== '') { $('#weightMode').val(q.wmode).trigger('change'); }
    restoreImportedAirframe();
    if (q.alt) { $('#altitude').val(q.alt); }
    if (q.battype) { $('#batteryType').val(q.battype); }
    if (q.cap) { $('#batteryCapacity').val(q.cap); }
    // 级联为异步加载：品牌 -> 型号 -> 桨 -> 串数，逐级等待目标选项出现
    eeWaitOption($('#motorBrand'), q.brand, function(ok) {
      if (!ok) { return; }
      $('#motorBrand').val(q.brand).trigger('change');
      eeWaitOption($('#motorModel'), q.model, function(ok2) {
        if (!ok2) { return; }
        $('#motorModel').val(q.model).trigger('change');
        eeWaitOption($('#propModel'), q.prop, function(ok3) {
          if (!ok3) { return; }
          $('#propModel').val(q.prop).trigger('change');
          eeWaitOption($('#voltageSelect'), q.voltage, function(ok4) {
            if (!ok4) { return; }
            $('#voltageSelect').val(q.voltage);
            var importedConfigKey = recommendationConfigKey();
            if (importedConfigKey) { recommendationPromptedKeys[importedConfigKey] = true; }
            $('#voltageSelect').trigger('change');
            restoreImportedAirframe();
            persistBrowserInputs();
            // 略等电调/拉力范围联动请求发出后再触发计算
            setTimeout(function() {
              restoreImportedAirframe();
              persistBrowserInputs();
              $('#calculateBtn').trigger('click');
            }, 400);
          });
        });
      });
    });
  }

  /* ═══════════ E2 改版：机体总览图 + 油门-拉力曲线（后端 thrust_curve 真实数据） ═══════════ */
  var ee2Mode = 'total';
  var ee2Curve = null;
  var ee2HoverPct = null;
  var ee2CurveSeq = 0, ee2CurveTimer = null;
  var ee2LastResult = null; /* 最近一次计算结果，供「保存 XML」导出 CopterSim 模型参数 */
  var EE2PAD = {l:36, r:12, t:14, b:22};
  var EE2FRAMES = {TRI:[3,1], Y6A:[3,2], QUAD:[4,1], HEXA:[6,1], OCTO_QUAD:[4,2], OCTO:[8,1]};
  var EE2AERO = {'0':'1.8','1':'2.1','2':'2.4','3':'2.7','4':'3.0'};

  function ee2Frame(){ return EE2FRAMES[$('#frameSelect').val()] || [4,1]; }

  function ee2ScrollFlash(id){
    var r = document.getElementById(id);
    if(!r) return;
    r.scrollIntoView({behavior:'smooth', block:'center'});
    r.classList.add('hl');
    window.setTimeout(function(){ r.classList.remove('hl'); }, 1400);
  }

  /* 机体俯视图：结构变图变 · 悬停全桨盘同亮 · 点击部件跳输入行 */
  function ee2DrawDrone(){
    var svg = document.getElementById('eeDrone');
    if(!svg) return;
    svg.innerHTML = '';
    var NS='http://www.w3.org/2000/svg';
    function el(tag,attrs,parent){var e=document.createElementNS(NS,tag);for(var k in attrs)e.setAttribute(k,attrs[k]);if(parent)parent.appendChild(e);return e;}
    var fr=ee2Frame(), ax=fr[0], ppa=fr[1];
    var cx=260, cy=148, armL=86, discR=32;
    var start=-90+(ax%2===0?180/ax:0);
    for(var i=0;i<ax;i++){
      var a=(start+i*360/ax)*Math.PI/180;
      var mx=cx+Math.cos(a)*armL, my=cy+Math.sin(a)*armL;
      el('line',{x1:cx,y1:cy,x2:mx,y2:my,stroke:'#9fb3af','stroke-width':6,'stroke-linecap':'round'},svg);
      var g=el('g',{'class':'hot motor'},svg);
      g.addEventListener('click',function(){ee2ScrollFlash('rowPower');});
      g.addEventListener('mouseenter',function(){svg.classList.add('hlm');});
      g.addEventListener('mouseleave',function(){svg.classList.remove('hlm');});
      el('circle',{cx:mx,cy:my,r:discR,fill:'rgba(128,203,196,.10)',stroke:'#3f9a90','stroke-width':1.5,'stroke-dasharray':'5 4','class':'disc'},g);
      if(ppa>1) el('circle',{cx:mx,cy:my,r:discR-7,fill:'none',stroke:'#3f9a90','stroke-width':1,'stroke-dasharray':'3 4',opacity:.7},g);
      el('circle',{cx:mx,cy:my,r:8,fill:'#3f9a90'},g);
      el('circle',{cx:mx,cy:my,r:3.4,fill:'#fff'},g);
    }
    var ta=start*Math.PI/180, tx=cx+Math.cos(ta)*armL, ty=cy+Math.sin(ta)*armL;
    var l1=el('text',{x:tx,y:ty-discR-8,'text-anchor':'middle','font-size':12,'font-weight':'bold',fill:'#2a3234'},svg);
    l1.textContent=($('#motorModel').val()||'—')+' × '+($('#propModel').val()||'—');
    var gc=el('g',{'class':'hot'},svg);
    gc.addEventListener('click',function(){ee2ScrollFlash('rowBatt');});
    el('circle',{cx:cx,cy:cy,r:30,fill:'#fff',stroke:'#3f9a90','stroke-width':2,'class':'disc'},gc);
    el('rect',{x:cx-13,y:cy-8,width:23,height:16,rx:2.5,fill:'#80CBC4'},gc);
    el('rect',{x:cx+10,y:cy-3.5,width:4,height:7,rx:1,fill:'#80CBC4'},gc);
    var bt=el('text',{x:cx,y:cy+21,'text-anchor':'middle','font-size':9.5,fill:'#7b8687','font-family':'Consolas'},gc);
    bt.textContent=($('#voltageSelect').val()||'?')+'S·'+($('#batteryCapacity').val()||'?')+'mAh';
    var gf=el('g',{'class':'hot'},svg);
    gf.addEventListener('click',function(){ee2ScrollFlash('rowFrame');});
    var ftxt=$('#frameSelect option:selected').text()+' · '+($('#weightValue').val()||'?')+'kg';
    var fw=ftxt.length*11+34;
    el('rect',{x:cx-fw/2,y:280,width:fw,height:25,rx:12.5,fill:'#fff',stroke:'#cfd8d7','class':'disc'},gf);
    var ft=el('text',{x:cx,y:297,'text-anchor':'middle','font-size':11.5,fill:'#2a3234'},gf);
    ft.textContent='✚ '+ftxt;
  }

  /* 曲线：21 采样点线性插值 */
  function ee2Ready(){ return !!($('#motorBrand').val() && $('#motorModel').val() && $('#propModel').val() && $('#voltageSelect').val()); }
  function ee2Interp(pct){
    if(!ee2Curve || !ee2Curve.points || !ee2Curve.points.length) return 0;
    var pts=ee2Curve.points;
    if(pct<=pts[0].throttle_pct) return pts[0].thrust_kg;
    for(var i=1;i<pts.length;i++){
      if(pct<=pts[i].throttle_pct){
        var a=pts[i-1], b=pts[i];
        var r=(pct-a.throttle_pct)/((b.throttle_pct-a.throttle_pct)||1);
        return a.thrust_kg+(b.thrust_kg-a.thrust_kg)*r;
      }
    }
    return pts[pts.length-1].thrust_kg;
  }
  function ee2DrawCurve(){
    var cv=document.getElementById('eeCurve');
    if(!cv) return;
    var card=document.getElementById('cardCurve');
    if(!ee2Ready() || !ee2Curve){ card.classList.add('locked'); } else { card.classList.remove('locked'); }
    var dpr=window.devicePixelRatio||1, W=cv.parentNode.clientWidth||500, H=252;
    cv.width=W*dpr; cv.height=H*dpr; cv.style.height=H+'px';
    var c=cv.getContext('2d'); c.setTransform(dpr,0,0,dpr,0,0); c.clearRect(0,0,W,H);
    if(!ee2Curve){ cv._d=null; return; }
    var factor=(ee2Mode==='total') ? (parseFloat(ee2Curve.total_factor)||1) : 1;
    var measuredPoints=(ee2Curve.measured_points && ee2Curve.measured_points.length)?ee2Curve.measured_points:[];
    var fittedPoints=(ee2Curve.fitted_points && ee2Curve.fitted_points.length)?ee2Curve.fitted_points:[];
    if(!measuredPoints.length && ee2Curve.source==='uavprop_csv'){ measuredPoints=ee2Curve.points||[]; }
    if(!fittedPoints.length && ee2Curve.source!=='uavprop_csv'){ fittedPoints=ee2Curve.points||[]; }
    var maxT=0;
    [ee2Curve.points||[],measuredPoints,fittedPoints].forEach(function(series){
      for(var i=0;i<series.length;i++){ maxT=Math.max(maxT, series[i].thrust_kg*factor); }
    });
    if(maxT<=0){ cv._d=null; return; }
    var mgv=(ee2Mode==='total')?(parseFloat(ee2Curve.total_weight_kg)||0):0;
    var ym=Math.max(0.2, Math.ceil(Math.max(maxT, mgv)*11)/10);
    var P=EE2PAD;
    function X(t){return P.l+(W-P.l-P.r)*t;}
    function Y(v){return H-P.b-(H-P.t-P.b)*(v/ym);}
    c.strokeStyle='#e8eeec'; c.fillStyle='#93a09e'; c.font='10px Consolas'; c.lineWidth=1;
    for(var g2=0; g2<=4; g2++){
      var yy=P.t+(H-P.t-P.b)*g2/4;
      c.beginPath(); c.moveTo(P.l,yy); c.lineTo(W-P.r,yy); c.stroke();
      c.textAlign='right'; c.fillText((ym*(1-g2/4)).toFixed(1), P.l-5, yy+3);
    }
    c.textAlign='center';
    [0,25,50,75,100].forEach(function(p){ c.fillText(p+'%', X(p/100), H-6); });
    if(ee2Mode==='total'){ c.fillStyle='rgba(224,96,77,.07)'; c.fillRect(X(.8),P.t,X(1)-X(.8),H-P.t-P.b); }
    var areaPoints=measuredPoints.length?measuredPoints:fittedPoints;
    if(ee2Mode==='single' && areaPoints.length){
      c.beginPath();
      for(var j=0;j<areaPoints.length;j++){ var pt=areaPoints[j]; var ax=X(pt.throttle_pct/100),ay=Y(pt.thrust_kg*factor); j?c.lineTo(ax,ay):c.moveTo(ax,ay); }
      c.lineTo(X(areaPoints[areaPoints.length-1].throttle_pct/100),Y(0));
      c.lineTo(X(areaPoints[0].throttle_pct/100),Y(0)); c.closePath();
      c.fillStyle='rgba(128,203,196,.16)'; c.fill();
    }
    function strokeSeries(series,color,width,dash){
      if(!series || series.length<2) return;
      c.beginPath();
      for(var k=0;k<series.length;k++){ var sp=series[k]; var sx=X(sp.throttle_pct/100),sy=Y(sp.thrust_kg*factor); k?c.lineTo(sx,sy):c.moveTo(sx,sy); }
      c.strokeStyle=color; c.lineWidth=width; c.setLineDash(dash||[]); c.stroke(); c.setLineDash([]);
    }
    strokeSeries(fittedPoints,'#607d9a',1.9,[6,4]);
    strokeSeries(measuredPoints,'#258f82',2.6,[]);
    var legend=[];
    if(measuredPoints.length){ legend.push({label:t('curveLegendMeasured'),color:'#258f82',dash:[]}); }
    if(fittedPoints.length){ legend.push({label:t('curveLegendFitted'),color:'#607d9a',dash:[6,4]}); }
    for(var li=0;li<legend.length;li++){
      var ly=P.t+8+li*17;
      c.beginPath(); c.moveTo(P.l+10,ly); c.lineTo(P.l+34,ly);
      c.strokeStyle=legend[li].color; c.lineWidth=2.2; c.setLineDash(legend[li].dash); c.stroke(); c.setLineDash([]);
      c.fillStyle='#52616d'; c.font='10.5px "Microsoft YaHei",sans-serif'; c.textAlign='left';
      c.fillText(legend[li].label,P.l+40,ly+3.5);
    }
    if(ee2Mode==='total'){
      if(mgv>0){
        var yW=Y(mgv);
        c.setLineDash([6,4]); c.strokeStyle='#e2622b'; c.lineWidth=1.6;
        c.beginPath(); c.moveTo(P.l,yW); c.lineTo(W-P.r,yW); c.stroke(); c.setLineDash([]);
        c.fillStyle='#e2622b'; c.font='10.5px Consolas'; c.textAlign='left';
        c.fillText('mg = '+mgv.toFixed(1)+' kg', P.l+6, yW-5);
      }
      if(ee2HoverPct!==null && !isNaN(ee2HoverPct)){
        var hv=ee2Interp(ee2HoverPct)*factor;
        var hx=X(ee2HoverPct/100), hy=Y(hv);
        c.setLineDash([3,3]); c.strokeStyle='#93a09e';
        c.beginPath(); c.moveTo(hx,H-P.b); c.lineTo(hx,hy); c.stroke(); c.setLineDash([]);
        c.beginPath(); c.arc(hx,hy,5.5,0,7); c.fillStyle='#e2622b'; c.fill();
        c.beginPath(); c.arc(hx,hy,9,0,7); c.strokeStyle='rgba(226,98,43,.4)'; c.lineWidth=2; c.stroke();
        c.fillStyle='#e2622b'; c.font='bold 11px Consolas'; c.textAlign='center';
        c.fillText(Math.round(ee2HoverPct)+'%', hx, hy-14);
      }
    }
    cv._d={ym:ym, W:W, H:H, factor:factor, mg:mgv};
    $('#crHov').text((ee2HoverPct===null||isNaN(ee2HoverPct))?'—':(Math.round(ee2HoverPct)+' %'));
    var dualSource=ee2Curve.source==='uavprop_csv' && measuredPoints.length && fittedPoints.length;
    var sourceText=dualSource?t('curveSrcDual'):(ee2Curve.source==='uavprop_csv'?t('curveSrcCsv'):t('curveSrcFormula'));
    $('#crSrc').text(sourceText).attr('title',ee2Curve.fit_rmse_pct===null||typeof ee2Curve.fit_rmse_pct==='undefined'?'':('RMSE '+ee2Curve.fit_rmse_pct+'%'));
    var top=ee2Curve.points[ee2Curve.points.length-1].thrust_kg*factor;
    $('#crMax').text(top.toFixed(2)+' kg');
  }
  function ee2RefreshCurve(){
    if(!ee2Ready()){ ee2Curve=null; ee2DrawCurve(); ee2SyncReads(); return; }
    var seq=++ee2CurveSeq;
    $.ajax({url:api, type:'POST', dataType:'json', data:buildRequestData('thrust_curve')})
      .done(function(resp){
        if(seq!==ee2CurveSeq) return;
        ee2Curve=(resp && resp.success && resp.curve)?resp.curve:null;
        ee2DrawCurve(); ee2SyncReads();
      })
      .fail(function(){ if(seq===ee2CurveSeq){ ee2Curve=null; ee2DrawCurve(); } });
  }
  function ee2ScheduleCurve(){
    ee2HoverPct=null; /* 输入变化后旧悬停点失效，待重新计算 */
    window.clearTimeout(ee2CurveTimer);
    ee2CurveTimer=window.setTimeout(ee2RefreshCurve, 280);
  }
  function ee2OnCalculated(result){
    var hover=(result && result.hover_perf)?result.hover_perf.throttle_pct:null;
    ee2HoverPct=(hover===null||typeof hover==='undefined')?null:parseFloat(hover);
    if(result && typeof result.total_weight_kg!=='undefined' && ee2Curve){
      ee2Curve.total_weight_kg=result.total_weight_kg;
    }
    ee2LastResult=result;                     /* 存结果，允许导出 XML */
    $('#btnSaveXml').prop('disabled', false);
    ee2DrawCurve();
  }

  /* ===== 导出 CopterSim 可加载的模型 XML（格式同 external/XML/F450.xml） ===== */
  function ee2XmlNum(v){
    /* 归一化为干净数值串：2.171e+0→2.171、2.142e-4→0.0002142（不丢精度）；空/非数按 0 输出 */
    if(v===null||typeof v==='undefined'||v===''){ return '0'; }
    var n=parseFloat(v);
    return isFinite(n) ? String(n) : '0';
  }
  function ee2BuildXml(result){
    var m=result.math_model||{}, h=result.hover_perf||{};
    var fr=ee2Frame(), axes=fr[0], perAxis=fr[1], rotors=axes*perAxis;
    /* ModelInfo Param0-13：控制模型参数（顺序与 CopterSim 一致） */
    var model=[m.mass_kg,m.g,m.jxx,m.jyy,m.jzz,m.d_m,m.ct,m.cm,m.cr,m.wb,m.jm,m.tm,m.cd,m.cmd];
    var modelCmt=['质量','重力加速度','转动惯量矩阵Jxx','Jyy','Jzz','机身半径','螺旋桨推力系数',
      '螺旋桨力矩系数','油门稳态转速','角速度wb','螺旋桨转动惯量','电机响应时间','空气阻力系数','旋转阻力系数'];
    /* HoverInfo Param0-7：悬停性能 */
    var hover=[h.time_min,h.throttle_pct,h.motor_current_a,h.motor_rpm,h.motor_power_w,
      h.battery_voltage_v,h.battery_current_a,h.efficiency_pct];
    var hoverCmt=['悬停时间','油门百分比','电机电流','电机转速','电机输出功率','电池电压','电池输出电流','能量效率'];
    /* FrameInfo Param0-3：机架（构型/噪声取默认，可在 CopterSim 内调整） */
    var frame=[rotors,axes,0,0];
    var frameCmt=['旋翼数','机臂数','构型','噪声水平'];
    function block(name,arr,cmt){
      var s='    <'+name+'>\n';
      for(var i=0;i<arr.length;i++){
        s+='        <!--'+cmt[i]+'-->\n        <Param'+i+'>'+ee2XmlNum(arr[i])+'</Param'+i+'>\n';
      }
      return s+'    </'+name+'>\n';
    }
    var xml='<?xml version="1.0" encoding="UTF-8"?>\n<ModelParameters>\n';
    xml+=block('ModelInfo',model,modelCmt);
    xml+=block('HoverInfo',hover,hoverCmt);
    xml+=block('FrameInfo',frame,frameCmt);
    xml+='    <!--noiseLevel-->\n    <NoiseAmplitude>0</NoiseAmplitude>\n';
    xml+='    <!--ClassID-->\n    <ClassID>-1</ClassID>\n';
    xml+='</ModelParameters>\n';
    return xml;
  }
  function ee2SaveXml(){
    if(!ee2LastResult){ setMessage(t('xmlNoResult')); return; }
    var xml=ee2BuildXml(ee2LastResult);
    var name=String(ee2LastResult.motor_model||'flyeval_model').replace(/[^0-9A-Za-z_\-]+/g,'_').replace(/^_+|_+$/g,'');
    if(!name){ name='flyeval_model'; }
    var blob=new Blob([xml],{type:'application/xml;charset=utf-8'});
    var url=URL.createObjectURL(blob);
    var a=document.createElement('a');
    a.href=url; a.download=name+'.xml';
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function(){ URL.revokeObjectURL(url); }, 1500);
  }
  function ee2SyncReads(){
    var fr=ee2Frame();
    $('#ovFrame').text($('#frameSelect option:selected').text()+' · ×'+(fr[0]*fr[1])+t('curveMotorsSuffix'));
    var esc=$('#escModel').val();
    $('#ovEsc').text(esc?esc:'—');
    if(ee2Curve && ee2Curve.points && ee2Curve.points.length){
      var f=parseFloat(ee2Curve.total_factor)||1;
      var lo=ee2Interp(50)*f, hi=ee2Curve.points[ee2Curve.points.length-1].thrust_kg*f;
      $('#ovRange').text(lo.toFixed(1)+' – '+hi.toFixed(1)+' kg');
    } else { $('#ovRange').text('—'); }
  }

  /* 气动系数：选档自动填值 / 手改自动切自定义（同步到后端参数 aeroCustom） */
  function ee2AeroFromSelect(){
    var v=$('#aeroShape').val();
    if(v!=='custom' && EE2AERO[v]){
      $('#aeroCoefShow').val(EE2AERO[v]);
      $('#aeroCustom').val(EE2AERO[v]);
    }
  }
  function ee2Init(){
    ee2AeroFromSelect();
    $('#aeroShape').on('change', ee2AeroFromSelect);
    $('#aeroCoefShow').on('input', function(){
      $('#aeroCustom').val($(this).val());
      if($('#aeroShape').val()!=='custom'){ $('#aeroShape').val('custom'); }
    });
    /* 游标 */
    var cv=document.getElementById('eeCurve'), tip=document.getElementById('eeCurveTip');
    if(cv && tip){
      cv.addEventListener('mousemove',function(e){
        var d=this._d;
        if(!d||!ee2Curve){ tip.style.opacity=0; return; }
        var r=this.getBoundingClientRect();
        var frac=(e.clientX-r.left-EE2PAD.l)/(d.W-EE2PAD.l-EE2PAD.r);
        if(frac<0||frac>1){ tip.style.opacity=0; return; }
        var v=ee2Interp(frac*100)*d.factor;
        var y=d.H-EE2PAD.b-(d.H-EE2PAD.t-EE2PAD.b)*(v/d.ym);
        tip.style.opacity=1;
        tip.style.left=(e.clientX-r.left)+'px';
        tip.style.top=y+'px';
        tip.textContent=Math.round(frac*100)+'% → '+v.toFixed(2)+' kg'+(d.mg?('（'+(v/d.mg).toFixed(2)+'×mg）'):'');
      });
      cv.addEventListener('mouseleave',function(){ tip.style.opacity=0; });
    }
    /* 曲线 tab */
    $('.ctabs button').on('click',function(){
      $('.ctabs button').removeClass('on');
      $(this).addClass('on');
      ee2Mode=$(this).data('m');
      $('#eeCurveTitle').text(ee2Mode==='total'?t('curveTotalTitle'):t('curveSingleTitle'));
      ee2DrawCurve();
    });
    ee2DrawDrone();
    ee2DrawCurve();
    $('#btnSaveXml').on('click', ee2SaveXml); /* 导出 CopterSim 模型 XML */
    $('#btnXmlHelp').on('click', showXmlHelpDialog);
    /* 输入联动：机体图即时重画（纯前端）；曲线防抖请求后端 */
    $('#frameSelect,#motorModel,#propModel,#voltageSelect,#weightMode').on('change', ee2DrawDrone);
    $('#batteryCapacity,#weightValue').on('input', ee2DrawDrone);
    $('#motorBrand,#motorModel,#propModel,#voltageSelect,#batteryType,#frameSelect,#weightMode,#aeroShape').on('change', ee2ScheduleCurve);
    $('#batteryCapacity,#weightValue,#altitude,#temperature,#batteryWeight,#aeroCoefShow').on('input', ee2ScheduleCurve);
    /* 任何后端响应完成后同步总览读数（含 loadEsc 异步填充的推荐电调） */
    $(document).ajaxComplete(function(){ ee2SyncReads(); });
    $(window).on('resize', function(){ ee2DrawDrone(); ee2DrawCurve(); });
  }

  $(function() {
    restoreBrowserInputs();
    loadMeta();
    applyI18n();
    updateWeightMode();
    updateAeroCustom();
    updateFramePic();

    $('#frameSelect').on('change', function() {
      updateFramePic();
      scheduleThrustRange();
      scheduleEstimatedRange();
    });
    $('#weightMode').on('change', function() {
      updateWeightMode();
      scheduleEstimatedRange();
    });
    $('#motorBrand').on('change', loadModels);
    $('#motorModel').on('change', function() {
      updateSelectTitle($(this));
      loadProps();
    });
    $('#propModel').on('change', function() {
      updateSelectTitle($(this));
      loadVoltages();
    });
    $('#voltageSelect').on('change', function() {
      updateSelectTitle($(this));
      loadEsc();
    });
    $('#weightValue').on('input change', function() {
      persistBrowserInputs();
      validateWeightAgainstEstimate();
    });
    $('#aeroShape').on('change', function() {
      updateAeroCustom();
      scheduleEstimatedRange();
    });
    $('#altitude,#temperature,#batteryType').on('input change', function() {
      scheduleThrustRange();
      scheduleEstimatedRange();
    });
    $('#frameSize').on('input change', persistBrowserInputs);
    $('#frameSize,#aeroCustom,#auxCurrent,#batteryCapacity,#batteryWeight').on('input change', scheduleEstimatedRange);
    $('#calculateBtn').on('click', calculate);
    window.applyEnduranceEvalLang = applyI18n;
    ee2Init();
    eeAutofillFromUrl();
  });
})(jQuery);
