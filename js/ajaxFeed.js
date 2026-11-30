
function reTrueMsgBtn(){
	var strTrue=$("#reTrueLoTime").val()+$("#reTrueThr").val()+$("#reTrueWeight").val()+$("#reTrueSpeed").val()+$("#reTrueDist").val()+$("#reTrueMsg").val();
	if(strTrue==""){
		alert(langDict["reTrueNoMsgErr"]);		
	}else{
		strTrue=$("#reTrueLoTime").val()+","+$("#reTrueThr").val()+","+$("#reTrueWeight").val()+","+$("#reTrueSpeed").val()+","+$("#reTrueDist").val();
		var trueMsg = "邮箱地址："+$("#reTrueEmail").val()+"\n计算数据："+strAjaxCalcData+"\n反馈数据："+strTrue+"\n留言信息："+$("#reTrueMsg").val();
		$.ajax({ //一个Ajax过程 
			type: "get", //以post方式与后台沟通 
			url : "php/CalcFeedback.php", //与此php页面沟通 
			data: {key1:strAjaxSend,key2:strAjaxReceived,key3:strTrue,key4:$("#reTrueEmail").val(),key5:$("#reTrueMsg").val(),key6:strAjaxCalcData,key7:trueMsg},
			error: function(){  
			   //alert('Error loading XML document');  
			},  
			success: function(data,status){//如果调用php成功 
				//$("#txtHint").html(unescape(data));
				alert(langDict["reTrueMsgSucc"]);
			}					
		});

	}
	$("#outInfoFbBtn").css("display","");	
	$("#outInfoFbBlk").css("display","none");		
	return;
}

	function testEmail(str){
		var reg = /^([a-zA-Z0-9]+[_|\_|\.]?)*[a-zA-Z0-9]+@([a-zA-Z0-9]+[_|\_|\.]?)*[a-zA-Z0-9]+\.[a-zA-Z]{2,3}$/;
		if(reg.test(str)){
			return true;
		}else{
		  return false;
		}
	}	
	
	jQuery(document).ready(function(){
		$('#contactform').submit(function(){
				$('#reqDwnldBtn').attr("disabled",true);
				//document.getElementById("commitbtn").style.backgroundColor = "gray";
				
				var action = $(this).attr('action');
				if($('#name').val()=="" || $('#email').val()=="" || $('#email').val()=="" || $('#company').val()==""){
					alert(langDict["contactMsgNaEmErr"]);
					return false;
				}
				
				if(!testEmail($('#email').val())){
					alert(langDict["contactEmailFormErr"]);
					return false;								
				}
				//var strr="姓名："+$('#name').val()+"\n"+"邮箱："+$('#email').val()+"\n"+"公司："+$('#company').val()+"\n"+"主题："+$('#subject').val()+"\n"+"内容："+$('#message').val();
				var emAddr = $('#email').val();
				var nmAddr = $('#name').val();
				var cpAddr = $('#company').val();
				var subAddr = $('#subject').val();
				var msgAddr = $('#message').val();
				var lanADDR = langDict["preLang"];
				$.post(action, { 
					msg:msgAddr,
					email:emAddr,
					name:nmAddr,
					company:cpAddr,
					subject:subAddr,
					lang:lanADDR
				},
					function(data){
						//alert(langDict["contactMsgSend"].", ".data);
						if(data==1){
							alert(langDict["contactMsgSend"]);
							$('#contSendMsgText').css("color","gray");
							window.location.href = "Dl300.html";
						}else{
							alert(langDict["contactMsgFail"]);
							$('#reqDwnldBtn').attr("disabled",false);
							window.location.href = "Dl300.html";
						}
						//$('#reqDwnldBtn').attr("disabled",false);					
					}
				); 
				return false;
		});
	});