//function

function getBrandLang(langArray, index){
	if(typeof(langArray)=="undefined"){
		return "";
	}
	if(typeof(langArray[index])=="undefined" || langArray[index]==""){
		return "";
	}
	return langArray[index];
}

function updateBrandSel(){
	if (!(typeof(Battery)=="undefined")){
		var obj=$("#inBattBrand");
		obj.children("option[value="+(-1)+"]").html(langDict["inChosenCustomText"]);
		obj.children("option[value="+(0)+"]").html(langDict["inChosenCommonText"]);

		for(var i=1;i<Battery.length;i++){
			var brandLang = getBrandLang(BatteryLang, i);
			if(brandLang!=""){
				obj.children("option[value="+i+"]").html(Battery[i][0]+" ( "+brandLang+" )");
			} else {
				obj.children("option[value="+i+"]").html(Battery[i][0]);
			}
		}

		var obj=$("#inPropBrand");
		obj.children("option[value="+(-1)+"]").html(langDict["inChosenCustomText"]);
		for(var i=0;i<Propeller.length;i++){
			var brandLang = getBrandLang(PropellerLang, i);
			if(brandLang!=""){
				obj.children("option[value="+i+"]").html(Propeller[i][0]+" ( "+brandLang+" )");
			} else {
				obj.children("option[value="+i+"]").html(Propeller[i][0]);
			}
		}
		obj=$("#inESCBrand");
		obj.children("option[value="+(-1)+"]").html(langDict["inChosenCustomText"]);
		obj.children("option[value="+(0)+"]").html(langDict["inChosenCommonText"]);
		for(var i=1;i<ESC.length;i++){
			var brandLang = getBrandLang(ESCLang, i);
			if(brandLang!=""){
				obj.children("option[value="+i+"]").html(ESC[i][0]+" ( "+brandLang+" )");
			} else {
				obj.children("option[value="+i+"]").html(ESC[i][0]);
			}
		}


		var obj=$("#inMotorBrand");
		obj.children("option[value="+(-1)+"]").html(langDict["inChosenCustomText"]);
		for(var i=0;i<Motor.length;i++){
			var brandLang = getBrandLang(MotorLang, i);
			if(brandLang!=""){
				obj.children("option[value="+i+"]").html(Motor[i][0]+" ( "+brandLang+" )");
			} else {
				obj.children("option[value="+i+"]").html(Motor[i][0]);
			}
		}

		obj=$("#UAVModel");
		obj.html("");
		for(var i=0;i<UAVData.length;i++){
			obj.append("<option value="+i+">"+UAVTypeName[UAVData[i][0]]+UAVData[i][1]+"<\/option>");
		}


        if(typeof UAVData !== "undefined" && UAVData.length==0){
            $("#UAVModel").css("display","none");
            $("#UAVModel_chzn").css("display","none");
        }else{
            $("#UAVModel").css("display","");
            $("#UAVModel_chzn").css("display","");
        }
		$("#inMotorBrand").trigger("liszt:updated");
		$("#inESCBrand").trigger("liszt:updated");
		$("#inBattBrand").trigger("liszt:updated");
		$("#inPropBrand").trigger("liszt:updated");
	  $("#UAVModel").trigger("liszt:updated");

		if(parseInt($("#inMotorBrand").val())==-1){
			if($("#inMotAdvTr").css("display")=="none"){
				$("#inMotorType_chzn").find("a span").text(langDict["inChosenSelText"]);
				$("#inMotorBrand_chzn").find("a span").text(langDict["inChosenSelText"]);
			}	else{
				$("#inMotorType_chzn").find("a span").text("");
			}
		}

		if(parseInt($("#inPropBrand").val())==-1){
			if($("#inPropAdvTr").css("display")=="none"){
				$("#inPropType_chzn").find("a span").text(langDict["inChosenSelText"]);
				$("#inPropBrand_chzn").find("a span").text(langDict["inChosenSelText"]);
			}	else{
				$("#inPropType_chzn").find("a span").text("");
			}
		}

		if(parseInt($("#inESCBrand").val())==-1){
			if($("#inESCAdvTr").css("display")=="none"){
				$("#inESCType_chzn").find("a span").text(langDict["inChosenSelText"]);
				$("#inESCBrand_chzn").find("a span").text(langDict["inChosenSelText"]);
			}	else{
				$("#inESCType_chzn").find("a span").text("");
			}
		}

		if(parseInt($("#inBattBrand").val())==-1){
			if($("#inBattAdvTr").css("display")=="none"){
				$("#inBattBrand_chzn").find("a span").text(langDict["inChosenSelText"]);
				$("#inBattType_chzn").find("a span").text(langDict["inChosenSelText"]);
			}	else{
				$("#inBattType_chzn").find("a span").text("");
			}
		}

		$("#UAVModel_chzn").find("a span").text(langDict["inChosenSelTextUAV"]);

		CalErrShow();
		CalShareShow();
		$("#outShareBar").html("");
		//$("#outShareText").html(langDict["outShareText"]);
		$("#outShareBar").share();

	}
}



function applyForwardResultHelpTooltip(element, helpMsg){
	var $element=$(element);
	if($element.closest(".basic, .detail").length===0){
		return false;
	}

	var wrapper=element.parentNode;
	var isGeneratedWrapper=wrapper && wrapper.getAttribute("data-result-help-for")===element.id;
	if(!helpMsg){
		if(isGeneratedWrapper){
			var wrapperParent=wrapper.parentNode;
			if(wrapper.classList.contains("k")){
				element.classList.add("k");
			}
			element.classList.remove("field-tip-text");
			wrapperParent.insertBefore(element,wrapper);
			wrapperParent.removeChild(wrapper);
		}
		$element.removeAttr("title");
		return true;
	}

	if(!isGeneratedWrapper){
		wrapper=document.createElement("span");
		wrapper.className="field-tip-label result-help-trigger";
		wrapper.setAttribute("data-result-help-for",element.id);
		wrapper.setAttribute("tabindex","0");

		if(element.classList.contains("k")){
			element.classList.remove("k");
			wrapper.classList.add("k");
		}

		element.parentNode.insertBefore(wrapper,element);
		wrapper.appendChild(element);
		element.classList.add("field-tip-text");

		var tooltip=document.createElement("span");
		tooltip.className="field-tooltip";
		tooltip.id=element.id+"HelpTooltip";
		tooltip.setAttribute("role","tooltip");
		var tooltipBody=document.createElement("span");
		tooltipBody.className="result-help-tooltip-body";
		tooltip.appendChild(tooltipBody);
		wrapper.appendChild(tooltip);
		wrapper.setAttribute("aria-describedby",tooltip.id);
	}

	var body=wrapper.querySelector(".result-help-tooltip-body");
	if(body){
		body.textContent=helpMsg;
	}
	$element.removeAttr("title");
	if(typeof window.initFieldTooltips === "function"){
		window.initFieldTooltips(wrapper.parentNode);
	}
	return true;
}


// Historical reference rate from output/motor-prices-all-20261022/exchange-rate.json.
var uavPriceUsdToCny = 6.6761;

function formatUavPriceCny(amount){
	var english = window.langDict && window.langDict.preLang == "en";
	var value = Number(amount) / (english ? uavPriceUsdToCny : 1);
	return (english ? "$" : "¥") + value.toLocaleString(english ? "en-US" : "zh-CN", {
		minimumFractionDigits: 2, maximumFractionDigits: 2
	});
}

function uavPriceConversionNote(){
	return window.langDict && window.langDict.preLang == "en"
		? " Converted at USD 1 = CNY 6.6761 (2026-10-21 reference rate)." : "";
}

function applyItemLang(inLang){

	/* 在 <html> 上标记当前语言，供需要按语言微调布局的 CSS 使用（中英文案长度差异较大）。
	   放在下方提前 return 之前，保证首次加载与语言未变时也能正确标记。 */
	document.documentElement.setAttribute("data-lang", inLang=="zh" ? "zh" : "en");

	if(inLang=="zh"){
		if("zh"==langDict["preLang"]){
			return;
		}
		jQuery.cookie("LangCookie", "zh");
		//setLangDictZh();
		setLangDict("zh");
		$("[id=VideoPolyv]").trigger("click");
	}	else {
		if("en"==langDict["preLang"]){
			return;
		}
		jQuery.cookie("LangCookie", "en");
		//setLangDictEn();
		setLangDict("en");
		$("[id=VideoYoutube]").trigger("click");
	}


	if(!($("#uiHomeText").html()==langDict["uiHomeText"])){
		$(document).attr("title",langDict["title"]);
		$("meta[name='description']").attr('content',langDict["descrip"]);
		$("meta[name='keywords']").attr('content',langDict["keywo"]);
		$("#inPropDiaUnit").html(langDict["inlenInchUnit"]);
		$("#inPropPitchUnit").html(langDict["inlenInchUnit"]);
		$("#inWindDegUnit").html(langDict["inWindDegUnit"]);

		$("[id$='Text']").each(function(){
			if(langDict[this.id]!="" && langDict[this.id]!=null){
				this.innerHTML=langDict[this.id];
			}
			var helpMsg=langDict[this.id+"Help"];
			if(applyForwardResultHelpTooltip(this,helpMsg)){
				return;
			}
			if(helpMsg!="" && helpMsg!=null){
				$(this).attr("title",helpMsg);
			}	else{
				$(this).attr("title","");
			}
		});
/*
		$("option[id$='Text']").each(function(){
			if(langDict[this.id]!="" && langDict[this.id]!=null){
				this.innerHTML=langDict[this.id];
			}
			var helpMsg=langDict[this.id+"Help"];
			if(helpMsg!="" && helpMsg!=null){
				$(this).attr("title",helpMsg);
			}	else{
				$(this).attr("title","");
			}
		});
		*/
	}

	updateBrandSel();
	$(".design-mode-tabs").attr("aria-label", langDict["designModeTabsLabel"] || "");
	$(".fe-menu-toggle").attr("aria-label", inLang=="en"
		? ($(".fe-menu-toggle").attr("aria-expanded")=="true" ? "Close navigation" : "Open navigation")
		: ($(".fe-menu-toggle").attr("aria-expanded")=="true" ? "收起导航" : "展开导航"));
	if(typeof window.applyEnduranceEvalLang === "function"){
		window.applyEnduranceEvalLang();
	}
	if(typeof window.applySelectionV2Lang === "function"){
		window.applySelectionV2Lang();
	}
	if(typeof window.applyUavAssistantLang === "function"){
		window.applyUavAssistantLang();
	}

}


function setLang(){
	if(lang=="zh"){
		applyItemLang("zh")
	}else if(lang=="en"){
		applyItemLang("en");
	}else{
		applyItemLang("en");
	}
}

function rollUp(obj){
	var obj1=$(obj).parent().parent();
	obj1.slideUp();

}

setLang();
if($(".chzn-select").length!=0){
	$(".chzn-select").chosen();
	$("#inMotorType_chzn").find("a span").text(langDict["inChosenSelText"]);
	$("#inPropType_chzn").find("a span").text(langDict["inChosenSelText"]);
	$("#inESCType_chzn").find("a span").text(langDict["inChosenSelText"]);
	$("#inBattType_chzn").find("a span").text(langDict["inChosenSelText"]);
	$("#inMotorBrand_chzn").find("a span").text(langDict["inChosenSelText"]);
	$("#inPropBrand_chzn").find("a span").text(langDict["inChosenSelText"]);
	$("#inESCBrand_chzn").find("a span").text(langDict["inChosenSelText"]);
	$("#inBattBrand_chzn").find("a span").text(langDict["inChosenSelText"]);
}
