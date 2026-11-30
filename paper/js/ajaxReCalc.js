

function clearRe1(){
	$(".reShowInfo").each(function(){
		$(this).find("td").each(function(){		
			$(this).html("");				
		});						
	});	
}

function ReCalc(){	
	//alert("功能暂时不可用，内测中，即将发布，敬请期待！");
		
		var reStrSend=$("#reCopterType option:selected").val()+","+$("#inTWeightOp option:selected").val()+","+$("#reTotWei").val()+","+$("#reHovTime").val()+","+$("#reAlt").val()+","+$("#reDesignOp option:selected").val()+","+$("#reBatDens").val();
		//alert(strTrue);
		//return;
		$.ajax({ //一个Ajax过程 
		type: "get", //以post方式与后台沟通 
		url : "php/ReCalcReq.php", //与此php页面沟通 
		data: {key:reStrSend},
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
					var tdObj=$(this).find("td").each(function(){
							var indexI=$(this).index();
							if(indexI==0){
								$(this).html(iTrNum+1);
							}else{
								$(this).html(str[indexI-1]);								
							}						
					});					
				}				
				iTrNum=iTrNum+1;									
			});						
		//alert(itemsNum);
		}		
		
	});	
	
}

function reCalcPaid(){
	if($("#reCopterType option:selected").val()==8){
			alert(langDict["OtherTypeAlertText"]);
			$("#reCopterType").get(0).selectedIndex = 1;
	}

	
	
}