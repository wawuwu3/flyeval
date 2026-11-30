<?php

  //header('Content-Type: text/html; charset=UTF-8');  
	//引入发送邮件类
	require("smtp.php"); 
	//使用163邮箱服务器
	$smtpserver = getenv('RFLYSIM_SMTP_HOST');
	//163邮箱服务器端口 
	$smtpserverport = (int) (getenv('RFLYSIM_SMTP_PORT') ?: 25);
	//你的163服务器邮箱账号
	$smtpusermail = getenv('RFLYSIM_SMTP_FROM');
	//收件人邮箱
	$smtpemailto = getenv('RFLYSIM_SMTP_TO');
	//你的邮箱账号(去掉@163.com)
	$smtpuser = getenv('RFLYSIM_SMTP_USER');//SMTP服务器的用户帐号 
	//你的邮箱密码
	$smtppass = getenv('RFLYSIM_SMTP_PASSWORD'); //SMTP服务器的用户密码 
	//邮件主题 
	$mailsubject = "flyeval联系邮件";
	//邮件内容 
	//echo $_POST['name'];
		
	$mailbody = $_POST['msg'];
	
	//$mailbody = "姓名：".$_POST['name']."\n邮箱：".$_POST['email']."\n公司：".$_POST['company']."\n主题：".$_POST['subject']."\n内容：".$_POST['message'];
	//邮件格式（HTML/TXT）,TXT为文本邮件 
	$mailtype = "TXT";
	//这里面的一个true是表示使用身份验证,否则不使用身份验证. 
	$smtp = new smtp($smtpserver,$smtpserverport,true,$smtpuser,$smtppass);
	//是否显示发送的调试信息 
	$smtp->debug = FALSE;
	//发送邮件
	if ($smtpserver && $smtpuser && $smtppass && $smtpusermail && $smtpemailto) {
		@$smtp->sendmail($smtpemailto, $smtpusermail, $mailsubject, $mailbody, $mailtype);
	}
?>