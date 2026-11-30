
var obj=$("#inBattBrand");
obj.html("");
obj.append("<option value="+(-1)+">"+langDict["inChosenCustomText"]+"<\/option>");
obj.append("<option value="+(0)+">"+langDict["inChosenCommonText"]+"<\/option>");
for(var i=1;i<Battery.length;i++){	
	obj.append("<option value="+i+">"+Battery[i][0]+"<\/option>");
}


obj.change(function(){


	var BattIndex = parseInt($("#inBattBrand").val());		
	$("#inBattType").html("");
		
	if(BattIndex!=-1){
		for(var i=1;i<Battery[BattIndex].length;i++){	
			$("#inBattType").append("<option value="+i+">"+Battery[BattIndex][i]+"<\/option>");
		}				
		$("#inBattAdvTr").css("display","none");	
		$("#inBattType").trigger("liszt:updated");								
	} else {			
		$("#inBattAdvTr").css("display","");		
		$("#inBattType").trigger("liszt:updated");	
	  $("#inBattType_chzn").find("a span").text("");					
	}	
	
	
	if(BattIndex==0){
		$("#inBattComSNumTd").css("display","");		
	}else{
		$("#inBattComSNumTd").css("display","none");				
	}	
	
	if(BattIndex!=-1&&BattIndex!=0){
		$("#inBattSNumTd").css("display","");		
	}else{
		$("#inBattSNumTd").css("display","none");				
	}		
	
	
	if(BattIndex == -1){
		$("#inBattTypeTD").css("display","none");
		$("#inBattTypeTD1").css("display","");
	} else {
		$("#inBattTypeTD").css("display","");
		$("#inBattTypeTD1").css("display","none");
	}	
	//$("#inBattType").css("dispaly","none");	
});	


obj=$("#inBattType1");
obj.html("");

for(var i=0;i<BattType.length;i++){
	if(i==0){
		obj.append("<option value="+i+" selected=''>"+BattType[i]+"<\/option>");
	}else{
		obj.append("<option value="+i+">"+BattType[i]+"<\/option>");			
	}			
}	


//obj=$("#inBattCapa");
//obj.html("");	
//for(var i=0;i<BattCapa.length;i++){
//	if(parseInt(BattCapa[i])==5000){
//		obj.append("<option value="+i+" selected=''>"+BattCapa[i]+"<\/option>");
//	}else{
//		obj.append("<option value="+i+">"+BattCapa[i]+"<\/option>");			
//	}	
//
//}		


//obj=$("#inBattCur");
//obj.html("");	
//for(var i=0;i<BattCur.length;i++){
//	if(i==4){
//		obj.append("<option value="+i+" selected=''>"+BattCur[i]+"<\/option>");
//	}else{
//		obj.append("<option value="+i+">"+BattCur[i]+"<\/option>");			
//	}	
//}	

obj=$("#inESCBrand");
obj.html("");
obj.append("<option value="+(-1)+">"+langDict["inChosenCustomText"]+"<\/option>");
obj.append("<option value="+(0)+">"+langDict["inChosenCommonText"]+"<\/option>");

for(var i=1;i<ESC.length;i++){	
	obj.append("<option value="+i+">"+ESC[i][0]+"<\/option>");
}

obj.change(function(){
	var ESCIndex = parseInt($("#inESCBrand").val());		
	$("#inESCType").html("");		
	if(ESCIndex!=-1){
		for(var i=1;i<ESC[ESCIndex].length;i++){	
			$("#inESCType").append("<option value="+i+">"+ESC[ESCIndex][i]+"<\/option>");
		}		
		$("#inESCAdvTr").css("display","none");	
		$("#inESCType").trigger("liszt:updated");		
	} else {	
		$("#inESCAdvTr").css("display","");		
		$("#inESCType").trigger("liszt:updated");	
	  $("#inESCType_chzn").find("a span").text("");					
	}	
	
	if(ESCIndex == -1){
		$("#inESCTypeTD").css("display","none");
		$("#inESCTypeTD1").css("display","");
	} else {
		$("#inESCTypeTD").css("display","");
		$("#inESCTypeTD1").css("display","none");
	}		
	
});	




obj=$("#inPropBrand");
obj.html("");
obj.append("<option value="+(-1)+">"+langDict["inChosenCustomText"]+"<\/option>");

for(var i=0;i<Propeller.length;i++){	
	obj.append("<option value="+i+">"+Propeller[i][0]+"<\/option>");
}

obj.change(function(){
	var PropIndex = parseInt($("#inPropBrand").val());		
	$("#inPropType").html("");		
	if(PropIndex!=-1){
		for(var i=1;i<Propeller[PropIndex].length;i++){	
			$("#inPropType").append("<option value="+i+">"+Propeller[PropIndex][i]+"<\/option>");
		}		
		$("#inPropAdvTr").css("display","none");	
		$("#inPropType").trigger("liszt:updated");		
	} else {	
		$("#inPropAdvTr").css("display","");		
		$("#inPropType").trigger("liszt:updated");	
	  $("#inPropType_chzn").find("a span").text("");					
	}	
	
	if(PropIndex == -1){
		$("#inPropTypeTD").css("display","none");
		$("#inPropTypeTD1").css("display","");
	} else {
		$("#inPropTypeTD").css("display","");
		$("#inPropTypeTD1").css("display","none");
	}	
	
	
});	





obj=$("#inMotorBrand");
obj.html("");	

obj.append("<option value="+(-1)+">"+langDict["inChosenCustomText"]+"<\/option>");
for(var i=0;i<Motor.length;i++){	
	obj.append("<option value="+i+">"+Motor[i][0]+"<\/option>");
}

obj.change(function(){
	var MotorIndex = parseInt($("#inMotorBrand").val());	
		
	$("#inMotorType").html("");	
	if(MotorIndex!=-1){

		for(var i=1;i<Motor[MotorIndex].length;i++){	
			$("#inMotorType").append("<option value="+i+">"+Motor[MotorIndex][i]+"<\/option>");
		}					
			
		$("#inMotAdvTr").css("display","none");	
		$("#inMotorType").trigger("liszt:updated");		
	}else{
	
		$("#inMotAdvTr").css("display","");		
		$("#inMotorType").trigger("liszt:updated");	
	  $("#inMotorType_chzn").find("a span").text("");					
	}

	if(MotorIndex == -1){
		$("#inMotorTypeTD").css("display","none");
		$("#inMotorTypeTD1").css("display","");
	} else {
		$("#inMotorTypeTD").css("display","");
		$("#inMotorTypeTD1").css("display","none");
	}
	
});	


$(".batSelec1").each(function(){
	$(this).html("");
	for(var i=0;i<20;i++){	
		if(i==0){
			$(this).append("<option value="+(i+1)+" selected=''>"+(i+1)+"<\/option>");
		}else{
			$(this).append("<option value="+(i+1)+">"+(i+1)+"<\/option>");
		}
	}		
});

$(".batSelec3").each(function(){
	$(this).html("");
	for(var i=0;i<20;i++){	
		if(i==2){
			$(this).append("<option value="+(i+1)+" selected=''>"+(i+1)+"<\/option>");
		}else{
			$(this).append("<option value="+(i+1)+">"+(i+1)+"<\/option>");
		}
	}		
});





//$(".chzn-select").chosen(); 
//$("#inMotorType_chzn").find("a span").text(langDict["inChosenSelText"]);
//$("#inPropType_chzn").find("a span").text(langDict["inChosenSelText"]);
//$("#inESCType_chzn").find("a span").text(langDict["inChosenSelText"]);
//$("#inBattType_chzn").find("a span").text(langDict["inChosenSelText"]);	
//setLang();
updateBrandSel();
//CalShareShow();