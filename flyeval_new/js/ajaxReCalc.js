var obj=$("#selectDatabaType");
obj.change(function(){
	if(isSelectionV2Mode()){
		return;
	}
	var DataIndex = parseInt($("#selectDatabaType").val());
	if(DataIndex==1){
		$("#reTotWei").val(1);
	}else{
		$("#reTotWei").val(0.5);
	}
});

var selectionV2HasCustomPreference = false;
var selectionV2PreferenceSource = "profile";

var selectionV2LangDict = {
	zh: {
		prefs: {
			endurance: ["续航时间", "更偏向长悬停、长航时"],
			payload: ["载荷能力", "更偏向可带更多任务载荷"],
			efficiency: ["能耗效率", "更偏向低电流、低功耗组合"],
			safety: ["安全余量", "更偏向电流和推力留有余量"],
			lightweight: ["整机轻量", "更偏向较轻的动力组合"]
		},
		levels: [
			[0, "不参与", "不作为排序倾向"],
			[25, "低", "轻微考虑"],
			[50, "中", "正常考虑"],
			[75, "高", "重点考虑"],
			[100, "优先", "优先考虑"]
		],
		sourceSmart: "当前：AI/任务推荐",
		sourceUser: "当前：手动调整",
		sourceProfile: "当前：用途默认",
		toggle: "推荐倾向",
		summaryTitle: "你更看重什么，系统就优先把这类方案排在前面",
		summaryDesc: "每项只有 5 档：不参与、低、中、高、优先；这些设置只影响推荐排序，基础安全约束仍由系统统一校验。",
		reset: "恢复用途默认",
		apply: "应用并计算",
		defaultLevel: "中"
	},
	en: {
		prefs: {
			endurance: ["Endurance", "Prefer longer hover/endurance time"],
			payload: ["Payload", "Prefer configurations with more mission payload"],
			efficiency: ["Efficiency", "Prefer lower current and lower power draw"],
			safety: ["Safety Margin", "Prefer current and thrust margin"],
			lightweight: ["Lightweight", "Prefer lighter propulsion combinations"]
		},
		levels: [
			[0, "Off", "Do not use this as a ranking preference"],
			[25, "Low", "Lightly considered"],
			[50, "Medium", "Normally considered"],
			[75, "High", "Strongly considered"],
			[100, "Priority", "Prioritized in ranking"]
		],
		sourceSmart: "Current: AI/task suggestion",
		sourceUser: "Current: manual tuning",
		sourceProfile: "Current: purpose default",
		toggle: "Preference",
		summaryTitle: "Tell the system what matters more, and those options will rank higher",
		summaryDesc: "Each item has 5 levels: Off, Low, Medium, High, Priority. These settings only affect ranking; baseline safety constraints are still checked by the system.",
		reset: "Restore purpose default",
		apply: "Apply and calculate",
		defaultLevel: "Medium"
	}
};

function selectionV2CurrentLang(){
	return window.langDict && window.langDict.preLang == "en" ? "en" : "zh";
}

function selectionV2Text(key){
	var lang = selectionV2CurrentLang();
	return selectionV2LangDict[lang][key] || selectionV2LangDict.zh[key] || key;
}

function getQueryValue(name){
	var search = window.location.search || "";
	if(search.length > 0 && search.charAt(0) == "?"){
		search = search.substring(1);
	}
	var parts = search.split("&");
	for(var i=0;i<parts.length;i++){
		if(parts[i] === ""){
			continue;
		}
		var pair = parts[i].split("=");
		var key = decodeURIComponent(pair[0]);
		if(key == name){
			return pair.length > 1 ? decodeURIComponent(pair.slice(1).join("=")) : "";
		}
	}
	return null;
}

function hasEnabledQueryFlag(name){
	var value = getQueryValue(name);
	if(value === null){
		return false;
	}
	value = String(value).toLowerCase();
	return value === "" || value === "1" || value === "true";
}

function isSelectionV2Mode(){
	if(window.forceSelectionV2Mode === true || window.forceSelectionV2Mode === "true" || window.forceSelectionV2Mode === 1){
		return true;
	}
	var algo = getQueryValue("algo");
	return algo !== null && String(algo).toLowerCase() == "v2";
}

function getReCalcReqUrl(){
	if(isSelectionV2Mode()){
		return "php/ReCalcReq_v2.php";
	}
	if(hasEnabledQueryFlag("uavprop10k_test") || hasEnabledQueryFlag("uavprop10k")){
		return "php/ReCalcReq_uavprop10k_test.php";
	}
	return "php/ReCalcReq.php";
}

function selectionV2SliderDefinitions(){
	var prefs = selectionV2LangDict[selectionV2CurrentLang()].prefs;
	return [
		{key:"endurance", label:prefs.endurance[0], hint:prefs.endurance[1]},
		{key:"payload", label:prefs.payload[0], hint:prefs.payload[1]},
		{key:"efficiency", label:prefs.efficiency[0], hint:prefs.efficiency[1]},
		{key:"safety", label:prefs.safety[0], hint:prefs.safety[1]},
		{key:"lightweight", label:prefs.lightweight[0], hint:prefs.lightweight[1]}
	];
}

function selectionV2Clip(value){
	value = parseInt(value, 10);
	if(isNaN(value)){
		value = 0;
	}
	if(value < 0){
		return 0;
	}
	if(value > 100){
		return 100;
	}
	return value;
}

function selectionV2CopyUiValues(values){
	return {
		endurance: values.endurance,
		payload: values.payload,
		efficiency: values.efficiency,
		safety: values.safety,
		lightweight: values.lightweight
	};
}

function selectionV2DefaultUiValuesForDesign(design){
	design = parseInt(design, 10);
	if(isNaN(design)){
		design = 0;
	}
	var defaults = {
		0: {endurance:90, payload:10, efficiency:50, safety:35, lightweight:10},
		1: {endurance:30, payload:90, efficiency:25, safety:50, lightweight:10},
		2: {endurance:10, payload:10, efficiency:10, safety:75, lightweight:80},
		3: {endurance:70, payload:30, efficiency:45, safety:45, lightweight:15},
		4: {endurance:25, payload:10, efficiency:25, safety:70, lightweight:60},
		5: {endurance:45, payload:90, efficiency:25, safety:50, lightweight:5},
		6: {endurance:45, payload:75, efficiency:25, safety:50, lightweight:10},
		7: {endurance:70, payload:30, efficiency:45, safety:45, lightweight:15},
		8: {endurance:90, payload:20, efficiency:45, safety:35, lightweight:15}
	};
	return selectionV2CopyUiValues(defaults[design] || {endurance:50, payload:40, efficiency:40, safety:40, lightweight:20});
}

function selectionV2CurrentDesignIndex(){
	var design = parseInt($("#reDesignOp option:selected").val(), 10);
	if(isNaN(design)){
		design = 0;
	}
	return design;
}

function selectionV2DefaultUiValues(){
	return selectionV2DefaultUiValuesForDesign(selectionV2CurrentDesignIndex());
}

function selectionV2WeightLevel(value){
	var levels = selectionV2DiscreteLevels();
	value = selectionV2ToDiscreteValue(value);
	for(var i=0;i<levels.length;i++){
		if(levels[i].value == value){
			return levels[i].label;
		}
	}
	return selectionV2Text("defaultLevel");
}

function selectionV2DiscreteLevels(){
	var raw = selectionV2LangDict[selectionV2CurrentLang()].levels;
	var out = [];
	for(var i=0;i<raw.length;i++){
		out.push({value:raw[i][0], label:raw[i][1], hint:raw[i][2]});
	}
	return out;
}

function selectionV2ToDiscreteValue(value){
	value = selectionV2Clip(value);
	if(value <= 0){
		return 0;
	}
	if(value <= 30){
		return 25;
	}
	if(value <= 60){
		return 50;
	}
	if(value <= 85){
		return 75;
	}
	return 100;
}

function selectionV2PreferenceSourceText(){
	if(selectionV2PreferenceSource == "smart_suggest"){
		return selectionV2Text("sourceSmart");
	}
	if(selectionV2PreferenceSource == "user"){
		return selectionV2Text("sourceUser");
	}
	return selectionV2Text("sourceProfile");
}

function selectionV2UpdateValueText(key, value){
	value = selectionV2ToDiscreteValue(value);
	$("#selectionV2Slider_" + key).val(value);
	$("#selectionV2Value_" + key).html(selectionV2WeightLevel(value));
	$('.selection-v2-option[data-pref-key="' + key + '"]').removeClass("is-selected");
	$('.selection-v2-option[data-pref-key="' + key + '"][data-pref-value="' + value + '"]').addClass("is-selected");
}

function selectionV2UpdatePreferenceMeta(){
	$("#selectionV2Source").html(selectionV2PreferenceSourceText());
}

function selectionV2SetUiValues(values){
	var defs = selectionV2SliderDefinitions();
	for(var i=0;i<defs.length;i++){
		var key = defs[i].key;
		var value = selectionV2ToDiscreteValue(values[key]);
		selectionV2UpdateValueText(key, value);
	}
	selectionV2UpdatePreferenceMeta();
}

function selectionV2PreferenceLevelToValue(level){
	if(level === null || typeof level == "undefined"){
		return null;
	}
	level = String(level).toLowerCase();
	if(level == "off" || level == "none" || level == "不参与"){
		return 0;
	}
	if(level == "low" || level == "低"){
		return 25;
	}
	if(level == "medium" || level == "mid" || level == "中"){
		return 50;
	}
	if(level == "high" || level == "高"){
		return 75;
	}
	if(level == "priority" || level == "top" || level == "优先"){
		return 100;
	}
	return null;
}

function selectionV2ApplyPreferenceLevels(levels, source){
	if(!isSelectionV2Mode() || !levels){
		return false;
	}
	if($("#selectionV2Pref").length <= 0){
		selectionV2InitPreferenceUi();
	}
	var current = selectionV2CollectUiValues();
	var changed = false;
	var keys = ["endurance", "payload", "efficiency", "safety", "lightweight"];
	for(var i=0;i<keys.length;i++){
		var value = selectionV2PreferenceLevelToValue(levels[keys[i]]);
		if(value !== null){
			current[keys[i]] = value;
			changed = true;
		}
	}
	if(!changed){
		return false;
	}
	selectionV2HasCustomPreference = true;
	selectionV2PreferenceSource = source || "smart_suggest";
	selectionV2SetUiValues(current);
	return true;
}

function selectionV2ApplyDefaultUi(){
	selectionV2HasCustomPreference = false;
	selectionV2PreferenceSource = "profile";
	selectionV2SetUiValues(selectionV2DefaultUiValues());
}

function selectionV2ReadMissionForSuggest(){
	return {
		design: selectionV2CurrentDesignIndex(),
		totalWeight: parseFloat($("#reTotWei").val()),
		hoverTime: parseFloat($("#reHovTime").val()),
		altitude: parseFloat($("#reAlt").val()),
		speed: parseFloat($("#reSpeed").val())
	};
}

function selectionV2SmartSuggestValues(mission){
	if(!mission){
		mission = {};
	}
	var values = selectionV2DefaultUiValuesForDesign(mission.design);
	var totalWeight = parseFloat(mission.totalWeight);
	var hoverTime = parseFloat(mission.hoverTime);
	var altitude = parseFloat(mission.altitude);
	var speed = parseFloat(mission.speed);
	if(isNaN(totalWeight)){
		totalWeight = 0;
	}
	if(isNaN(hoverTime)){
		hoverTime = 0;
	}
	if(isNaN(altitude)){
		altitude = 0;
	}
	if(isNaN(speed)){
		speed = 0;
	}

	if(totalWeight >= 20){
		values.payload += 18;
		values.safety += 12;
		values.lightweight -= 8;
	}
	if(totalWeight >= 40){
		values.payload += 10;
		values.safety += 10;
	}
	if(hoverTime >= 30){
		values.endurance += 22;
		values.efficiency += 12;
		values.payload -= 8;
	}
	if(altitude >= 2000){
		values.safety += 22;
		values.endurance += 8;
	}
	if(speed >= 15 || mission.design == 4){
		values.safety += 10;
		values.lightweight += 12;
		values.endurance -= 5;
	}

	return {
		endurance: selectionV2Clip(values.endurance),
		payload: selectionV2Clip(values.payload),
		efficiency: selectionV2Clip(values.efficiency),
		safety: selectionV2Clip(values.safety),
		lightweight: selectionV2Clip(values.lightweight)
	};
}

function selectionV2SmartSuggest(){
	var values = selectionV2SmartSuggestValues(selectionV2ReadMissionForSuggest());
	selectionV2HasCustomPreference = true;
	selectionV2PreferenceSource = "smart_suggest";
	selectionV2SetUiValues(values);
}

function selectionV2SmartSuggestForMission(mission){
	if(!isSelectionV2Mode()){
		return false;
	}
	if($("#selectionV2Pref").length <= 0){
		selectionV2InitPreferenceUi();
	}
	if(!mission){
		return false;
	}
	var normalizedMission = {
		design: typeof mission.design != "undefined" ? mission.design : mission.design_purpose,
		totalWeight: typeof mission.totalWeight != "undefined" ? mission.totalWeight : mission.total_weight,
		hoverTime: typeof mission.hoverTime != "undefined" ? mission.hoverTime : mission.hover_time,
		altitude: mission.altitude,
		speed: mission.speed
	};
	var values = selectionV2SmartSuggestValues(normalizedMission);
	selectionV2HasCustomPreference = true;
	selectionV2PreferenceSource = "smart_suggest";
	selectionV2SetUiValues(values);
	return true;
}

function selectionV2CollectUiValues(){
	var defs = selectionV2SliderDefinitions();
	var values = {};
	for(var i=0;i<defs.length;i++){
		var key = defs[i].key;
		values[key] = selectionV2Clip($("#selectionV2Slider_" + key).val());
	}
	return values;
}

function selectionV2JsonNumber(value){
	return String(Math.round(value * 1000) / 1000);
}

function getSelectionV2PreferenceJson(){
	if(!isSelectionV2Mode() || !selectionV2HasCustomPreference){
		return "";
	}
	var ui = selectionV2CollectUiValues();
	var safety = ui.safety / 100;
	var speed = parseFloat($("#reSpeed").val());
	var design = selectionV2CurrentDesignIndex();
	var speedWeight = (!isNaN(speed) && speed >= 15) || design == 4 ? 0.2 : 0;
	var source = selectionV2PreferenceSource == "smart_suggest" ? "smart_suggest" : "user";
	return "{" +
		"\"version\":\"1.0\"," +
		"\"source\":\"" + source + "\"," +
		"\"weights\":{" +
			"\"endurance\":" + selectionV2JsonNumber(ui.endurance / 100) + "," +
			"\"payload\":" + selectionV2JsonNumber(ui.payload / 100) + "," +
			"\"efficiency\":" + selectionV2JsonNumber(ui.efficiency / 100) + "," +
			"\"current_margin\":" + selectionV2JsonNumber(safety * 0.6) + "," +
			"\"thrust_margin\":" + selectionV2JsonNumber(safety * 0.4) + "," +
			"\"lightweight\":" + selectionV2JsonNumber(ui.lightweight / 100) + "," +
			"\"speed\":" + selectionV2JsonNumber(speedWeight) +
		"}" +
	"}";
}

function selectionV2InjectStyle(){
	if($("#selectionV2Style").length > 0){
		return;
	}
	var css = "";
	css += ".selection-v2-pref{display:flex;align-items:center;flex:0 0 auto;width:auto;margin:0;padding:0;font-size:13px;}";
	css += ".selection-v2-pref-head{display:flex;align-items:center;justify-content:flex-start;height:58px;text-align:left;padding:0;line-height:58px;}";
	css += ".selection-v2-pref button{width:120px;height:28px;border:1px solid #999;background:#fff;color:#000;padding:0 8px;margin:0;cursor:pointer;font-size:14px;line-height:26px;text-align:center;white-space:nowrap;position:relative;font-weight:normal;box-shadow:none;appearance:none;-webkit-appearance:none;border-radius:0;}";
	css += ".selection-v2-pref button:hover{border-color:#666;color:#000;}";
	css += ".selection-v2-pref button:active,.selection-v2-pref button.is-feedback-active,#selectionV2Toggle.is-open{border-color:#157a96!important;background:#157a96!important;color:#fff!important;}";
		css += ".selection-v2-mode{display:none;}";
	css += ".selection-v2-source{display:inline-block;width:142px;margin-left:16px;color:#007482;font-size:13px;line-height:58px;white-space:nowrap;}";
	css += ".selection-v2-panel{width:966px;max-width:966px;box-sizing:border-box;background:#fff;border-top:1px solid #e3e3e3;border-bottom:1px solid #e3e3e3;padding:14px 18px 16px 18px;overflow:hidden;}";
	css += ".selection-v2-summary{padding:0 0 8px 0;color:#555;line-height:1.5;}";
	css += ".selection-v2-summary-title{font-size:13px;color:#222;font-weight:bold;}";
	css += ".selection-v2-summary-desc{font-size:12px;color:#666;}";
	css += ".selection-v2-table{table-layout:fixed;width:100%;}";
	css += ".selection-v2-pref-label{width:190px;color:#333;vertical-align:middle;}";
	css += ".selection-v2-label-main{font-size:13px;color:#222;white-space:nowrap;}";
	css += ".selection-v2-label-hint{font-size:11px;color:#777;line-height:1.35;white-space:nowrap;}";
	css += ".selection-v2-options{display:flex;gap:8px;align-items:center;}";
	css += ".selection-v2-pref .selection-v2-option{width:70px;min-width:70px;margin-left:0;padding:5px 8px;font-size:12px;border:1px solid #cfd8dc;background:#fff;color:#333;box-shadow:none;appearance:none;-webkit-appearance:none;border-radius:0;}";
	css += ".selection-v2-option.is-selected{border-color:#157a96!important;background:#157a96!important;color:#fff!important;box-shadow:none!important;}";
	css += ".selection-v2-pref-value{width:54px;color:#007482;text-align:center;font-weight:bold;white-space:nowrap;}";
	css += ".selection-v2-actions{text-align:right;padding-top:10px;}";
	$("head").append('<style type="text/css" id="selectionV2Style">' + css + '</style>');
}

function selectionV2BuildPreferencePanel(){
	var defs = selectionV2SliderDefinitions();
	var levels = selectionV2DiscreteLevels();
	var html = "";
	html += '<div id="selectionV2Pref" class="selection-v2-pref">';
	html += '<div class="selection-v2-pref-head">';
	html += '<button type="button" id="selectionV2Toggle">' + selectionV2Text("toggle") + '</button>';
	html += '<span class="selection-v2-source" id="selectionV2Source">' + selectionV2Text("sourceProfile") + '</span>';
	html += '</div>';
	html += '</div>';
	html += '<div id="selectionV2Panel" class="selection-v2-panel">';
	html += '<div class="selection-v2-summary">';
	html += '<div class="selection-v2-summary-title">' + selectionV2Text("summaryTitle") + '</div>';
	html += '<div class="selection-v2-summary-desc">' + selectionV2Text("summaryDesc") + '</div>';
	html += '</div>';
	html += '<table class="selection-v2-table" cellpadding="3" cellspacing="0" width="100%">';
	for(var i=0;i<defs.length;i++){
		html += '<tr>';
		html += '<td class="selection-v2-pref-label"><div class="selection-v2-label-main">' + defs[i].label + '</div><div class="selection-v2-label-hint">' + defs[i].hint + '</div></td>';
		html += '<td>';
		html += '<input type="hidden" class="selection-v2-slider" data-pref-key="' + defs[i].key + '" id="selectionV2Slider_' + defs[i].key + '" />';
		html += '<div class="selection-v2-options">';
		for(var j=0;j<levels.length;j++){
			html += '<button type="button" class="selection-v2-option" title="' + levels[j].hint + '" data-pref-key="' + defs[i].key + '" data-pref-value="' + levels[j].value + '">' + levels[j].label + '</button>';
		}
		html += '</div>';
		html += '</td>';
		html += '<td class="selection-v2-pref-value" id="selectionV2Value_' + defs[i].key + '">' + selectionV2Text("defaultLevel") + '</td>';
		html += '</tr>';
	}
	html += '</table>';
	html += '<div class="selection-v2-actions">';
	html += '<button type="button" id="selectionV2Reset">' + selectionV2Text("reset") + '</button>';
	html += '<button type="button" id="selectionV2Apply">' + selectionV2Text("apply") + '</button>';
	html += '</div>';
	html += '</div>';
	return html;
}

/* 双击气泡是动态创建的，不在 langs.js 的 id 式填充范围内，需要单独取词 */
function uiMpTipText(){
	if(typeof langDict !== "undefined" && langDict["reMpTipText"]){
		return langDict["reMpTipText"];
	}
	return "双击查看该配置的基本信息和模型参数";
}

function applySelectionV2Lang(){
	// 放在下方提前 return 之前：非 V2 模式下气泡同样需要跟随语言切换
	$(".mp-tip").text(uiMpTipText());
	if(!isSelectionV2Mode() || $("#selectionV2Pref").length <= 0){
		return;
	}
	var values = selectionV2CollectUiValues();
	var wasVisible = $("#selectionV2Panel").is(":visible");
	$("#selectionV2Pref").remove();
	$("#selectionV2Panel").remove();
	selectionV2InitPreferenceUi();
	selectionV2SetUiValues(values);
	if(wasVisible){
		$("#selectionV2Panel").show();
	}
}

window.applySelectionV2Lang = applySelectionV2Lang;

function selectionV2InitPreferenceUi(){
	if(!isSelectionV2Mode() || $("#selectionV2Pref").length > 0){
		return;
	}
	selectionV2InjectStyle();
	var slot = $("#selectionV2Slot");
	var target = $("#reItemOutText").closest("div");
	if(slot.length > 0){
		slot.prepend(selectionV2BuildPreferencePanel());
	}else if(target.length > 0){
		target.before(selectionV2BuildPreferencePanel());
	}else{
		$(".slider").prepend(selectionV2BuildPreferencePanel());
	}
	selectionV2ApplyDefaultUi();
	$("#selectionV2Panel").appendTo("#inlinePanelSlot").hide();

	$("#selectionV2Toggle").click(function(){
		var open = !$("#selectionV2Panel").is(":visible");
		$(".uav-assistant-root").removeClass("is-open");
		$(".uav-assistant-panel").removeClass("is-open").hide();
		$(this).toggleClass("is-open", open).addClass("is-feedback-active");
		window.setTimeout(function(){ $("#selectionV2Toggle").removeClass("is-feedback-active"); }, 180);
		$("#selectionV2Panel").stop(true, true)[open ? "slideDown" : "slideUp"](120);
	});
	$(".selection-v2-option").click(function(){
		var key = $(this).attr("data-pref-key");
		var value = selectionV2ToDiscreteValue($(this).attr("data-pref-value"));
		selectionV2UpdateValueText(key, value);
		selectionV2HasCustomPreference = true;
		selectionV2PreferenceSource = "user";
		selectionV2UpdatePreferenceMeta();
		$(this).addClass("is-feedback-active");
		var btn = this;
		window.setTimeout(function(){ $(btn).removeClass("is-feedback-active"); }, 180);
	});
	$("#selectionV2Reset").click(function(){
		selectionV2ApplyDefaultUi();
	});
	$("#selectionV2Apply").click(function(){
		$("#selectionV2Panel").slideUp(120);
		$("#selectionV2Toggle").removeClass("is-open");
		ReCalc();
	});
	$("#reDesignOp").change(function(){
		if(!selectionV2HasCustomPreference){
			selectionV2ApplyDefaultUi();
		}
	});
}

$(function(){
	selectionV2InitPreferenceUi();
	setTimeout(selectionV2InitPreferenceUi, 300);
});

if(window.addEventListener){
	window.addEventListener("load", function(){
		selectionV2InitPreferenceUi();
		setTimeout(selectionV2InitPreferenceUi, 600);
	});
}


function clearRe1(){
	$(".reShowInfo").each(function(){
		$(this).find("td").each(function(){		
			$(this).html("");				
		});						
	});	
}

/* 逆向求解「计算中」状态：按钮转圈并禁用，结果区盖蒙层。
   旧版设计页无对应元素，jQuery 空集合上调用会自动跳过，不受影响。 */
function setReCalcLoading(isLoading){
	var $btn = $("#reverseCalcBtn");
	if(isLoading){
		$btn.addClass("is-loading").prop("disabled", true);
		$("#reResultCard").addClass("is-calculating");
	}else{
		$btn.removeClass("is-loading").prop("disabled", false);
		$("#reResultCard").removeClass("is-calculating");
	}
}

function ReCalc(){
	//alert("功能暂时不可用，内测中，即将发布，敬请期待！");

		// 求解中重复点击直接忽略，避免并发请求把结果表写乱
		if($("#reverseCalcBtn").hasClass("is-loading")){ return; }

		var reStrSend=$("#reCopterType option:selected").val()+","+$("#inTWeightOp option:selected").val()+","+$("#reTotWei").val()+","+$("#reHovTime").val()+","+$("#reAlt").val()+","+$("#reDesignOp option:selected").val()+","+$("#reBatType option:selected").val()+","+$("#selectDatabaType option:selected").val()+","+$("#reSpeed").val();
		var reData = {key:reStrSend};
		var prefJson = getSelectionV2PreferenceJson();
		if(prefJson !== ""){
			reData.pref = prefJson;
		}
		//alert(strTrue);
		//return;
		clearRe1();
		setReCalcLoading(true);
		$.ajax({ //一个Ajax过程
		type: "get", //以post方式与后台沟通
		url : getReCalcReqUrl(), //与此php页面沟通
		data: reData,
		complete: function(){ //无论成功、失败还是超时都要恢复按钮，避免卡在「求解中」
			setReCalcLoading(false);
		},
		error: function(){
		   //alert('Error loading XML document');
		},
		success: function(data,status){//如果调用php成功
			//$("#txtHint").html(unescape(data));
			//
		var resp = data;
									
		resps = resp.split(";");
	//$("#outStrShow1").html($("#outStrShow1").html()+"<br>"+resp);		
		//$("#outStrShow1").html($("#outStrShow1").html()+"<br>"+resp);
		
		$("#outStrShow").html("");
		$("#outStrShow").val("");
		var errCd = resps[1];		
		if(!(errCd==""||errCd==null)){
			
			$("#outStrShow").val("0,"+errCd);						
			CalErrShow();
			clearRe1();
			return;
		}
		

		var wrnCd = resps[2];
		if(!(wrnCd==""||wrnCd==null)){
			$("#outStrShow").val("30,"+wrnCd);				
		}
		CalErrShow();			
			
		var itemsNum=resps.length-3;
		
		var iTrNum=0;
		$(".reShowInfo").each(function(){
				if(iTrNum < itemsNum){
					str=resps[iTrNum+3].split(",");
					var combo="";
					if(str.length>=10 && str[str.length-1].indexOf("|")>=0){ combo=str[str.length-1]; str=str.slice(0,str.length-1); }
					if(str.length == 8 && $(".reShowInfo:first td").length >= 10){
						str.splice(7, 0, "");
					}
					var resultFrameSize=parseFloat(str[4]);
					var resultTotalWeight=parseFloat(str[8]);
					var tdObj=$(this).find("td").each(function(){
							var indexI=$(this).index();
							if(indexI==0){
								$(this).html(iTrNum+1);
							}else{
								$(this).html(str[indexI-1]);
							}
					});
					// 整行可双击查看模型参数（仅新站且带定位包时）
					if(window.flyevalNewSite && combo!==""){
						$(this).addClass("mp-clickable")
							.data("mpCombo",combo)
							.data("mpFrameSize",isFinite(resultFrameSize)&&resultFrameSize>0?resultFrameSize:"")
							.data("mpTotalWeight",isFinite(resultTotalWeight)&&resultTotalWeight>0?resultTotalWeight:"");
					}else{
						$(this).removeClass("mp-clickable").removeData("mpCombo").removeData("mpFrameSize").removeData("mpTotalWeight");
					}
				}else{
					$(this).find("td").each(function(){
						$(this).html("");
					});
					$(this).removeClass("mp-clickable").removeAttr("title").removeData("mpCombo").removeData("mpFrameSize").removeData("mpTotalWeight");
				}				
				iTrNum=iTrNum+1;									
			});						
		//alert(itemsNum);
		}		
		
	});	
	
}

/* 仅在新站设计页：推荐结果整行双击跳转查看模型参数（单击/拖选复制不受影响） */
$(function(){
	if(!window.flyevalNewSite){ return; }
	var $mpTip = $('<div class="mp-tip"></div>').text(uiMpTipText()).appendTo("body").hide();
	$(document).on("mouseenter", ".reShowInfo.mp-clickable", function(){ $mpTip.show(); });
	$(document).on("mousemove", ".reShowInfo.mp-clickable", function(e){
		var left = e.pageX + 16;
		var tipW = $mpTip.outerWidth() || 220;
		// 靠近视口右缘时翻转到指针左侧，避免气泡被截断
		if (e.clientX + 16 + tipW > $(window).width() - 8) { left = e.pageX - tipW - 16; }
		$mpTip.css({ left: left, top: e.pageY + 18 });
	});
	$(document).on("mouseleave", ".reShowInfo.mp-clickable", function(){ $mpTip.hide(); });
	$(document).on("dblclick", ".reShowInfo.mp-clickable", function(){
		var combo = $(this).data("mpCombo");
		if(combo){ $mpTip.hide(); showModelParams($(this), combo); }
	});
});

/* ===== 模型参数：整行点击后，新标签页打开评估页自动填充并计算 ===== */
function mapCopterToFrame(v){
	var m={"3:1":"TRI","4:1":"QUAD","6:1":"HEXA","8:1":"OCTO","3:2":"Y6A","4:2":"OCTO_QUAD"};
	return m[v]||"QUAD";
}
function reverseBatteryTypeKey(v){
	var idMap={"0":"lipo","1":"lihv","2":"liion","3":"lfp"};
	var key=String(v||"").toLowerCase().replace(/[^a-z0-9]/g,"");
	if(key==="lipo"||key==="lihv"||key==="liion"||key==="lfp"){
		return key;
	}
	return idMap[String(v)]||"lipo";
}
function showModelParams($tr,combo){
	var p=combo.split("|"); // brand|model|voltage|prop|capacity|battery_type
	var resultWeight=parseFloat($tr.data("mpTotalWeight"));
	var resultFrameSize=parseFloat($tr.data("mpFrameSize"));
	var hasResultWeight=isFinite(resultWeight)&&resultWeight>0;
	var hasResultFrameSize=isFinite(resultFrameSize)&&resultFrameSize>0;
	var params={
		ef:"1",
		brand:p[0], model:p[1], voltage:p[2], prop:p[3], cap:(p[4]||""),
		battype:reverseBatteryTypeKey(p[5]||$("#reBatType").val()),
		frame:mapCopterToFrame($("#reCopterType option:selected").val()),
		wmode:hasResultWeight?"0":$("#inTWeightOp option:selected").val(),
		weight:hasResultWeight?resultWeight:$("#reTotWei").val(),
		framesize:hasResultFrameSize?resultFrameSize:"",
		alt:$("#reAlt").val()
	};
	var qs=[];
	for(var k in params){ if(params.hasOwnProperty(k)){ qs.push(encodeURIComponent(k)+"="+encodeURIComponent(params[k])); } }
	qs.push("_ts="+(new Date()).getTime()); // 防缓存：确保每次打开的都是服务器最新版评估页
	// 新标签页打开评估页，带参数自动填充并计算
	window.open("eval.html?"+qs.join("&"), "_blank");
}

function reCalcPaid(){
	if($("#reCopterType option:selected").val()==8){
			alert(langDict["OtherTypeAlertText"]);
			$("#reCopterType").get(0).selectedIndex = 1;
	}

	
	
}
