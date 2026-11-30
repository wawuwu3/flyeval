function setLangDict(lan){
	if(lan=="en"){
		langDict=new Array();
		langDict["preLang"]="en";

		langDict["title"]="flyeval - Flying Evaluation|estimate performance of UAV|multicopter|multirotor|quadcopter|quadrotor performance evaluation|endurance calculation|多旋翼性能评估|多旋翼评测|性能评测";	
		langDict["descrip"]="A performance evaluation website for multicopters or multirotors . Users can obtain the detail evaluations after providing the body frame parameters, the environment and propulsion system parameters.";
		langDict["keywo"]="flyeval,multicopter,multirotor,quadrotor,quadcopter,UAV,flying,evaluation,performance,test,motor,propeller,calculation,calc,esc,weight,speed,KV,current,voltage,Capacity,Frame,Load,Mathematical,Model,motor,battery,esc,electric";
		
		langDict["uiLabNameText"]="Flying Evaluation";
		$(".LabName").css("margin-top","30px");	
		

		langDict["uiHomeText"]="HOME";	
		langDict["uiNewsText"]="NEWS";
		langDict["uiHelpText"]="HELP";
		
		langDict["uiAboutText"]="ABOUT US";	
		
		langDict["uiContactText"]="BUGS&CONTACT";
		langDict["uiLangText"]="LANGUAGE ▼";
		langDict["uiLang0Text"]="&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;English&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;";
		langDict["uiLang1Text"]="&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;中文&nbsp;&nbsp;&nbsp;&nbsp;";	

		
		//Item title
		langDict["inFrameShTitle"]="Frame Shape";	
		langDict["inNumRotorsText"]="# of Rotors";
		langDict["inTWeightText"]="Total Weight";
		
		langDict["inTWeightOp0Text"]="Total Weight";
		langDict["inTWeightOp1Text"]="Load Weight";
		langDict["inTWeightOp2Text"]="Frame+Load Weight";	
		
		langDict["inFrLenText"]="Frame Size";
		langDict["inShapAeroText"]="Aero Design";
		langDict["inShapAeroOp0Text"]="excellent";
		langDict["inShapAeroOp1Text"]="good";
		langDict["inShapAeroOp2Text"]="medium";
		langDict["inShapAeroOp3Text"]="poor";
		langDict["inShapAeroOp4Text"]="very poor";

		langDict["inMaxTiltOp0Text"]="No Limit";
		langDict["inAltText"]="Altitude";

		langDict["inTempText"]="Air Temperature";
				
		langDict["inFCUBrandText"]="FCU Brand";


		//扩展词条
		langDict["inTBatRanText"]="Min. Battery Capacity";	
		langDict["inSafePowText"]="Max. Takeoff Throttle";	
		langDict["inMaxTiltText"]="FCU Max. Tilt Limit";	
		langDict["inAddCurText"]="FCU & Attaches Current";	

		
	  // Battery title name dic
		langDict["inBattBrandText"]="Battery Brand" ; 
		langDict["inBattType1Text"]="Cell Type";			
		langDict["inBattTypeText"]="Model";	
		langDict["inBattStructText"]="Cell Structure";	
		langDict["inBattCapaText"]="Capacity";
		langDict["inBattCurText"]="Max. Const. C";
		langDict["inBattTWeightText"]="Weight";
		langDict["inBattReText"]="Resistance";
		langDict["inBattComSNumText"]="Cell Structure";
		langDict["inBattSNumText"]="Bettery Assembly";

		//Nav help
		langDict["uiNewsTextHelp"]="news and updates of the website";
		langDict["uiHelpTextHelp"]="Tell you how to use this website";
		langDict["uiContactTextHelp"]="If you have any question, you can contact us";
		langDict["uiLangTextHelp"]="Change the display language";
		langDict["uiLang0TextHelp"]="Dispaly in English";
		langDict["uiLang1TextHelp"]="Display in Chinese";	
		langDict["uiUnitTextHelp"]="Change the display units\nChoose British unit (ft,oz) or metric unit(m,kg)";
		langDict["uiUnitMeTextHelp"]="m, kg, N ……";
		langDict["uiUnitEnTextHelp"]="inch, oz, lbf ……";

		langDict["inFrameShTitleHelp"]="Frame structure of the MultiCopter";
		langDict["inTWeightTextHelp"]="The total weight of the MultiCopter, \nincluding the battery and the load weight";
		langDict["inFrLenTextHelp"]="The distance of two rotors along the frame diameter";
		langDict["inShapAeroTextHelp"]="The aerodynamic shape of the MultiCopter:\nexcellent  ：designed according to the principle of pneumatics, the air resistance is very small \n  good    ：The surface is sealed smooth \nmedium  ：Normal shape like F450, no customed shell\n  poor     ：no customed shell, and there are attached pendants like camera and mount \nvery poor：Something exists that can induce very big air drag ";
		langDict["inAltTextHelp"]="The altitude that the MultiCopter is flying";
		langDict["inTempTextHelp"]="The air temperature during the flight";


		//ESC Names
		langDict["inESCBrandText"]="ESC Brand";
		langDict["inESCTypeText"]="Model";
		langDict["inESCContIText"]="Constant Discharge Current";
		langDict["inESCMaxIText"]="Max. Cont. Current";
		langDict["inESCRText"]="Resistance";

		langDict["inESCMaxVText"]="Max. Lipo Cells";
		langDict["inChoNotText"]="(*Optional)";
		langDict["inChoWeightText"]="Weight ";


		// Motor title name
		
		langDict["inMotorBrandText"]="Motor Brand:";
		langDict["inMotorTypeText"]="Model:";
		langDict["inMotorKvText"]="KV (rmp/V torque)"	
		langDict["inNoLoCurText"]="No-load Current-Voltage";
		langDict["inMotorLimitCurText"]="Limit Power or Current (10s)";
		langDict["inMotorRText"]="Internal Resistance";
		langDict["inMotorLenText"]="Case Length";
		langDict["inChoOutLenText"]="Outer Diameter ";
		
		//Propeller
		langDict["inPropBrandText"]="Propeller Brand";
		langDict["inPropTypeText"]="Model:";	
		langDict["inPropDiaText"]="Diameter";
		langDict["inPropPitchText"]="Pitch";
		langDict["inPropbladeText"]="Blade Num";

		langDict["inPropDiaUnitText"]="Inch";	
		langDict["inPropPitchUnitText"]="Inch";

		
		//
		langDict["Custom"]="Customized..";
			
		
		//other
		langDict["inMotorBrandSelText"]="Customized..."	
		

		langDict["inChosenSelText"]="Select an Option..";
		langDict["inChosenCustomText"]="* Customized...";
		langDict["inChosenCommonText"]="* Common...";


		//Results items
		langDict["outCalcText"]="Calculate !";
		langDict["outBasInfoText"]="Basic Information";
		langDict["outHoverTimeText"]="Hovering Time";
		langDict["outLoadWeightText"]="Remaining Load";
		langDict["outFlyAltText"]="Max. Takeoff Altitude";
		langDict["outFlyRangeText"]="Flying Range";
		langDict["outForSpeedText"]="Forward Speed";
		langDict["outMultiText"]="MultiCopters";
		langDict["outShareText"]="Share";
		langDict["outDetInfoText"]="Detail Information";	
		

		langDict["outHoverPerfText"]="Hovering Performance";
		langDict["outMaxThrPerfText"]="Max. Throttle Performance";
		langDict["outIntPerfText"]="Integral Performance";

		langDict["outHovTimeText"]="Hovering Time";
		langDict["outHovThrPercText"]="Throttle Percentage";
		langDict["outHovMotCurText"]="Motor Current";
		langDict["outHovMotRPMText"]="Motor Speed";
		langDict["outHovMotPwrText"]="Motor Power";
		langDict["outHovBattVolText"]="Battery Voltage";
		langDict["outHovBattCurText"]="Battery Current";
		langDict["outHovEffText"]="Power Efficiency";
		
		
		langDict["outMaxTimeText"]="Flying Time";
		langDict["outMaxLiftText"]="Total Lift";
		langDict["outMaxMotCurText"]="Motor Current";
		langDict["outMaxMotRPMText"]="Motor Speed";
		langDict["outMaxMotPwrText"]="Motor Power";
		langDict["outMaxBattVolText"]="Battery Voltage";
		langDict["outMaxBattCurText"]="Battery Current";
		langDict["outMaxEffText"]="Power Efficiency";

		langDict["outTotGenFlyText"]="Normal Operation";
		langDict["outTotRemLoadText"]="Remaining Load";
		langDict["outTotMaxAltText"]="Max. Takeoff Altitude";
		langDict["outTotMaxTiltText"]="Max. Tilt Angle";
		langDict["outTotMaxSpeedText"]="Max. Forward Speed";
		//langDict["outTotMaxClimbAcText"]="Max. Climb Accel.";
		langDict["outTotWeightText"]="Total Weight";
		langDict["outTotMaxRangText"]="Max. Flying Range";
		langDict["outTotWindResiText"]="Wind Resistance";

		langDict["outWindDegText"]="Degree";	
	
		langDict["reTureTitleText"]="Error feedback: the autonomous learning and calibration algorithms are applied, which will make the results more and more precise.";
		langDict["reTrueLoTimeText"]="Actual Hovering Time";
		langDict["reTrueThrText"]="Throttle Percent";
		langDict["reTrueWeightText"]="Total Weight";
		langDict["reTrueSpeedText"]="Max. Forward Speed";
		langDict["reTrueDistText"]="Flying Distance";
		langDict["reTrueMsgText"]="Results Inaccuracy / Database Completion / Suggestions or Opinion / Expected New Function / Your Contact Details";
		langDict["reTrueSendText"]="Send Feedback";

		langDict["reTrueEmailText"]="E-Mail";
		langDict["reTrueNoMsgErr"]="No effective feedback data, click OK to return.";
		langDict["reTrueMsgSucc"]="Thanks for your feedback, the feedback data have been received.";


		langDict["outMathModelText"]='Mathematical Model&nbsp;&nbsp;(<a  target="_blank" href="js/MathModelDocEn.pdf">Doc</a>)';
		langDict["outTotMassText"]="MultiCopter Mass";
		langDict["outGText"]="Acceleration of Gravity";
		langDict["outInMatText"]="MultiCopter Inertia Matrix";
		langDict["outInMat1Text"]="J=diag(J<sub>xx</sub>, J<sub>yy</sub>, J<sub>zz</sub>)";		
		langDict["outdMcText"]="Distance of Motor to Center";
		langDict["outCtText"]="Propeller Thrust Coef. (T<sub>p</sub>/&#969;²)";
		langDict["outCmText"]="Propeller Moment Coef. (M<sub>p</sub>/&#969;²)";
		langDict["outCRText"]="Throttle σ to Motor steady speed &#969;<sub>ss</sub>";
		langDict["outWbText"]="&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;( &#969;<sub>ss</sub>=C<sub>R</sub>*σ+&#969;<sub>b</sub> )";
		langDict["outJmText"]="Motor-Propeller Inertia";
		langDict["outTmText"]="Motor Response Time Constant";
		langDict["outCdText"]="MultiCopter Air-Drag Coef. (D/v²)";

		//逆向建模
		langDict["uiDesignText"]="<span style='color:#f00;'>DESIGN(Beta)<span>";
		langDict["reCopterTypeText"]="Frame Type";
		langDict["reCopterTypeOp0Text"]="TriCopter";
		langDict["reCopterTypeOp1Text"]="QuadCopter";
		langDict["reCopterTypeOp2Text"]="HexaCopter";
		langDict["reCopterTypeOp3Text"]="OctoCopter";
		langDict["reCopterTypeOp4Text"]="18PropsCopter";
		langDict["reCopterTypeOp5Text"]="3Axes-6Props(Y6)";
		langDict["reCopterTypeOp6Text"]="4Axes-8Props(X8)";
		langDict["reCopterTypeOpOtherText"]="Others (Charge)";
		langDict["OtherTypeAlertText"]="This is a paid function, you can contact us and describe your detail configuration, we will calculate the optimum configuration for you.";
		
		langDict["reTotWeiText"]="Total Weight";
		langDict["reHovTimeText"]="Hovering Time";
		langDict["reAltText"]="Flying Altitude";
		langDict["reDesignText"]="Design Application";			
		langDict["reDesignOp0Text"]="Hovering Flight";
		langDict["reDesignOp1Text"]="Heavy Load"
		langDict["reDesignOp2Text"]="Aerobatic Flight";
		langDict["reDesignOp3Text"]="Aerial Photography";
		langDict["reDesignOp4Text"]="Hight Speed Flight";
		langDict["reDesignOp5Text"]="Plant Protection";
		langDict["reDesignOp6Text"]="Package Delivery";
		langDict["reDesignOp7Text"]="Patrol Inspection";
		langDict["reDesignOp8Text"]="Spy Monitoring";
		
		langDict["reBatDensText"]="Battery Density ";
		langDict["reCalcText"]="Reverse Solution!";
		langDict["reItemOutText"]="Recommended Configurations";
		
		langDict["reTabNumText"]="Num.";
		langDict["reTabMotText"]="Moter";
		langDict["reTabEscText"]="ESC";
		langDict["reTabPropText"]="Propeller";
		langDict["reTabBattText"]="Battery";
		langDict["reTabFrSzText"]="Frame Size";
		langDict["reTabHvTmText"]="Hovering Time";
		langDict["reTabRmLdText"]="Remaining Load";
		langDict["reTotWeiText"]="Weight";
		
		//error
		langDict["errValTooSmall"]="Error: the input is too small. Please try again. "	;	
		langDict["warValTooSmall"]="Warning: the input seems too small. "	;	
		langDict["tipAttUnit"]="Tip: the unit is ";
		langDict["errNoNum"]="Error: the input is not a number!";
		langDict["errPosiNum"]="Error: the input should be positive.";
		langDict["errNumBigTh"]="Error: the input should be bigger than ";
		langDict["errNumSmalTh"]="Error: the input should be smaller than ";
		
		
		langDict["errMotParaMiss"]="Error: Please fill out the motor parameters.";
		langDict["errPropParaMiss"]="Error: Please fill out the propeller parameters.";	
		langDict["errESCParaMiss"]="Error: Please fill out the Electronic Speed Control (ESC) parameters.";
		langDict["errBattParaMiss"]="Error: Please fill out the battery parameters.";		
		langDict["errNumBtw"]="Error: The input number should be located between ";
		langDict["errNumBtw0"]=" and ";	
		langDict["errNumBtw1"]=".";
			
		langDict["contactInfoText"]=" \
			    <h2>Contact Info</h2> \
			    <div class='bg'></div>\
			    <p>Department of Automatic Control，School of Automation Science and Electrical Engineering.<br>\
			   Beijing University of Aeronautics and Astronautics (BUAA), i.e. Beihang University.<br>\
			   No.37, XueYuan Road, HaiDian District Beijing, 100191 P.R. China</p>\
			    <p><strong>Tel:</strong> 86-10-82338464;<br>\
			       <strong>Fax:</strong> 86-10-82338414;<br>\
	       <strong>Email：</strong><br>\
	      Associate Prof. Quan:&nbsp;&nbsp;<a href='Mailto:qq_buaa@buaa.edu.cn?subject=Contact from flyeval.com'>qq_buaa@buaa.edu.cn</a>; <br> \
	      Dr. Dai&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;:&nbsp;&nbsp;<a href='Mailto:dai@buaa.edu.cn?subject=Contact from flyeval.com'>dai@buaa.edu.cn</a>;<br> \
	    </p>  	\
	    	<p>\
	       Use WeChat to scan the following QR Code to follow our WeChat public account (id:buaarfly)\
	      </p>     \
		";

		langDict["contactTitleText"]="\
	      <h2>Contact Form</h2> <br> \
	      <p>Our website is on the development stages, so there are many problem or bug exist. Welcome to contact us about your opinions or suggestions or anything you want to talk to us. We will response your message as soon as possible. Thank you. </p> <br> \
		";
			
		langDict["contactMsgNaEmErr"]="Please fulfill the Name, Email and Message items."
		langDict["contactMsgSend"]="Thank you. Your message has been sent, and we will response you as soon as possible. "
		langDict["contactEmailFormErr"]	="Wrong email format, please check that you input the right email adress."
		
		langDict["contactNameText"]="your name";
		langDict["contactEmailText"]="Your email";	
		langDict["contactCompText"]="Company Name";
		langDict["contactSubjText"]="Subject";		
		langDict["contactMsgText"]="message";
		langDict["contSendMsgText"]="Send Message";
		
		
		ErrCode=new Array();
		
		ErrCode["0"]="Error: <br>";		
		ErrCode["1"]="* the motor current is excessive，please verify the limits (current, power, rpm) of the motor defined by the manufacturer.";
		ErrCode["2"]="* the current exceeds the max current of the esc，please choose a bigger esc.";
		ErrCode["3"]="* the battery current over the limit of the maximum discharge rate,please change another battery.";
		ErrCode["4"]="* The all-up weight is too excessive to take off.";
		ErrCode["5"]="* The vehicle body frame doesn't match with the chosen propeller, please change the body frame or the propeller.";
		ErrCode["6"]="* The flight height over the limit, please verify your factual flight height.";
		ErrCode["7"]="* the database is not connected."
		ErrCode["8"]="* error exists in the transmitted data."
		ErrCode["9"]="* battery voltage exceeds the ESC voltage limit, please check the esc or battery information.";		
		ErrCode["10"]="* there is no matching results, please check your inputs and try again.";
		ErrCode["30"]="Warning: <br>";
		ErrCode["31"]="* The throttle should be less than 80% to ensure better maneuverability.";
		ErrCode["32"]="* The assembled vehicle has low efficiency.";
		ErrCode["33"]="* the input hovering time is unreasonable, the results is bad.";
		
		BatteryLang=[""];
		ESCLang=[""];
		MotorLang=[""];
		PropellerLang=[""];
		ShareDef=langDict["descrip"];
		ShareMsg=["My MultiCopter can hover about "," minutes, Longer than about ","% MultiCopters. The evalution results is very accurate, come and test the performances of your own MultiCopters!"];
				
	}else if(lan=="zh"){
		langDict=new Array();
		langDict["preLang"]="zh";

		langDict["title"]="flyeval - Flying Evaluation|多旋翼性能评估|多旋翼评测|性能评测|四旋翼评估评测|无人机性能评估|性能估算|多轴性能|performance of UAV|multicopter|quadcopter|quadrotor performance evaluation";
		langDict["descrip"]="多旋翼性能评估,性能测试,性能评测,飞行测试,无人机各项性能.用户可以简单的输入多旋翼的尺寸,器件品牌型号等信息,网站输出多旋翼续航时间,飞行速度,数学模型等结果.";
		langDict["keywo"]="flyeval,flying,evaluation,无人机,多旋翼,四旋翼,多轴,四轴,性能,评测,评估,估算,电机,电调,电池,航模,模型,飞机,转速,飞行速度,阻力,转动惯量,multicopter,multirotor,quadrotor,quadcopter";
		langDict["uiLabNameText"]="飞 行 评 测 <br> <span style='font-size:24px;'>&nbsp;Flying Evaluation<\/span>";	
		$(".LabName").css("margin-top","19px");
		
		//导航栏名称和帮助
		langDict["uiHomeText"]="首页";	
		
		langDict["uiNewsText"]="新闻";
		
		langDict["uiHelpText"]="帮助";

		langDict["uiAboutText"]="关于我们";
		
		langDict["uiContactText"]="反馈&联系";
		
		langDict["uiLangText"]="语言&nbsp; ▼";
		
		langDict["uiLang0Text"]="English";
		
		langDict["uiLang1Text"]="&nbsp;&nbsp;中文";	
		
		
		//第一栏基本参数栏标题帮助
		langDict["inFrameShTitle"]="机架造型";	
		langDict["inFrameShTitleHelp"]="多旋翼机架结构";			
		
		langDict["inTWeightText"]="整机重量";
		langDict["inTWeightTextHelp"]="飞机的整体质量, \n包括电池负重等";	
		
		langDict["inTWeightOp0Text"]="整机重量";
		langDict["inTWeightOp1Text"]="负载重量";
		langDict["inTWeightOp2Text"]="机架+负载总重量";
		
		langDict["inFrLenText"]="机架轴距";
		langDict["inFrLenTextHelp"]="电机最大外接圆直径\n对于四旋翼即为两对侧电机距离";	
		
		langDict["inShapAeroText"]="外形气动";	
		langDict["inShapAeroTextHelp"]="飞机的气动设计情况:\n非常好：外壳设计遵循气动原理, 阻力很小\n  好    ：有外壳, 封装较好, 无大外置部件(如云台)\n一般   ：无外壳, 电池紧凑外置,一般机架\n  差    ：无外壳, 外置电池云台等负载\n非常差：无外壳, 违背气动设计, 空气阻力很大";
		langDict["inShapAeroOp0Text"]="非常好";
		langDict["inShapAeroOp1Text"]="好";
		langDict["inShapAeroOp2Text"]="一般";
		langDict["inShapAeroOp3Text"]="差";
		langDict["inShapAeroOp4Text"]="很差";

		langDict["inAltText"]="飞行海拔";
		langDict["inAltTextHelp"]="飞机预定飞行的海拔高度";	
		
		langDict["inTempText"]="空气温度";
		langDict["inTempTextHelp"]="飞行时空气温度";


		//扩展词条
		langDict["inTBatRanText"]="电池放电下限";	
		langDict["inSafePowText"]="安全起飞油门上限";	
		langDict["inMaxTiltText"]="飞控最大倾角";	
		langDict["inAddCurText"]="飞控&附件电流";	
		langDict["inMaxTiltOp0Text"]="无限制";



		//电池词条
		langDict["inBattBrandText"]="电池品牌" ;
		langDict["inBattBrandTextHelp"]="选择电池的品牌, 或者选择自定义输入详细参数\n选择\"自定义..\"会弹出详细的参数输入栏, 可以详细设置电池参数\n选择\"常用...\"弹出一些常用的电池配置条目" ; 	
		 
		langDict["inBattType1Text"]="电芯类型";	
		langDict["inBattType1TextHelp"]="Li-Po：锂电池\nNi-MH：镍氢电池\nLi-Fe：锂铁电池\n……";	

		langDict["inTBatRanVoSelText"]="单节电芯电压范围";	
		langDict["inTBatRanVoSelTextHelp"]="单节电芯的电压范围，此处目前只对Li-Po电池有效";	
		
		langDict["inBattTypeText"]="型号";
		langDict["inBattTypeTextHelp"]="如Li-Po 2S-7.4V-40C-1800mAh, 其中：\nLiPo：电芯类型为锂电池\n2S：有2个3.7V电芯单元串联而成\n7.4V：电池额定电压为7.4V\n40C：放电倍率, 最大允许放电电流为40倍电池容量, 即40*1800mA=72A\n1800mAh：电池容量,以1800mA电流放电可持续1h";	
					
		langDict["inBattStructText"]="电芯串联结构";
		langDict["inBattStructTextHelp"]="如3S表示整个电池由3节电芯(比如：Li-Po电芯为3.7V)组成\n此时电压为3.7V*3=11.1V";
			
		langDict["inBattCapaText"]="容量";
		langDict["inBattCapaTextHelp"]="电池容量, 单位是毫安时(mAh) \n例如5000mAh表明电池以5000mA的电流放电,可以工作一个小时";
				
		langDict["inBattCurText"]="持续放电倍率";	
		langDict["inBattCurTextHelp"]="最大持续放电倍率：\n最大允许的持续放电电流(mA)除以电池容量大小\n如果电池容量为5000mAh, 放电倍率为20C, 表明电池\n最大允许持续通过的电流大小为5000*20mA=100A";
		
		langDict["inBattReText"]="内阻";
		langDict["inBattReTextHelp"]="电池内阻, 单位为mΩ";
		
		langDict["inBattComSNumText"]="电芯串并联结构";
		langDict["inBattComSNumTextHelp"]="电池电芯串并联结构, 如3S2P表示整个电池由3节电芯(Li-Po电芯为3.7V)组成\n先3块电压为3.7V的锂电池电芯串联为11.1V电池\n再拿2块11.1V电池并联, 得到3S2P结构";

		langDict["inBattSNumText"]="电池串联-并联组合";
		langDict["inBattSNumTextHelp"]="将成品电池再次串联或者并联组成更高电压或容量的电池\n电池串联会使电压翻倍而容量不变，电池并联容量翻倍电压不变。";

		// 电机词条
		langDict["inMotorBrandText"]="电机品牌:";
		langDict["inMotorBrandTextHelp"]="选择电机的品牌, 或者选择自定义输入详细参数\n选择\"自定义..\"会弹出详细的参数输入栏, 可以详细设置电机参数" ;  		
		
		langDict["inMotorTypeText"]="型号:";
		langDict["inMotorTypeTextHelp"]="电机型号, 形如C2822-KV1200, \"C\"表示电机的系列, \n\"28\"表示电机定子直径(mm), \"22\"表示转子直径(mm)\n\"KV1200\"表示电机KV值(转/伏特)";	
		
		langDict["inMotorKvText"]="KV值 (转每分/电压)";
		langDict["inMotorKvTextHelp"]="定义为转速/伏特, 意思为输入电压增加1伏特, 无刷电机空转转速增加的转速值";
				
		langDict["inNoLoCurText"]="空载电流 - 电压";
		langDict["inNoLoCurTextHelp"]="给一定电压(一般10V), 不加桨叶时(空载)电机的电流";	
		
		langDict["inMotorLimitCurText"]="最大持续电流(10s)";
		langDict["inMotorLimitCurTextHelp"]="电机允许的最大持续电流, 以该电流持续运行超过一定时间, 电机可能烧毁";	
		
		langDict["inMotorRText"]="内阻";
		langDict["inMotorRTextHelp"]="电机的内阻, 会产生热损耗";	

		langDict["inChoOutLenText"]="外直径 &nbsp;";
		langDict["inChoOutLenTextHelp"]="电机外圈最大直径，单位mm";	
		

		//电调词条
		langDict["inESCBrandText"]="电调品牌";
		langDict["inESCBrandTextHelp"]="选择电调的品牌, 或者选择自定义输入详细参数\n选择\"自定义..\"会弹出详细的参数输入栏, 可以详细设置电调参数\n选择\"常用...\"弹出一些常用的电调配置条目";	
		
		langDict["inESCTypeText"]="型号";
		langDict["inESCTypeTextHelp"]="电调型号, 一般以最大允许的持续电流作为型号命名标准";	
		
		langDict["inESCContIText"]="持续电流";
		langDict["inESCContITextHelp"]="电调最大允许的持续电流, 超过该值一段时间电调可能烧毁, 低于此值电调可持续稳定工作";
		
		langDict["inESCMaxIText"]="最大电流";
		langDict["inESCMaxITextHelp"]="最大允许通过的瞬时电流";
		
		langDict["inESCMaxVText"]="电压最大锂电节数";
		langDict["inESCMaxVTextHelp"]="用锂电池的电芯节数表示，3S的话表示最大支持3S的电池也就是3.7*3=11.1V的工作电压，4.2*3=12.6V的最大电压";	
			
		langDict["inESCRText"]="内阻";
		langDict["inESCRTextHelp"]="电调的内部电阻, 会产生热损耗";	

		
		
		//桨叶词条
		langDict["inPropBrandText"]="螺旋桨品牌";
		langDict["inPropBrandTextHelp"]="选择螺旋桨的品牌, 或者选择自定义输入详细参数\n选择\"自定义..\"会弹出详细的参数输入栏, 可以详细设置螺旋桨参数";
		
		langDict["inPropTypeText"]="型号";	
		langDict["inPropTypeTextHelp"]="螺旋桨型号, 如10×47SF中, \"10\"表示螺旋桨的直径为10英寸, \"47\"表示螺距为4.7英寸\n\"SF\"表示慢速桨. 注意:105×45表示直径为10.5英寸.";	
		
		langDict["inPropDiaText"]="外径";
		langDict["inPropDiaTextHelp"]="螺旋桨外径, 单位为英寸";
		
		langDict["inPropPitchText"]="螺距";
		langDict["inPropPitchTextHelp"]="也叫桨距, 假设螺旋桨在一种不能流动的介质中旋转, 那么螺旋桨每转一圈, 就会向前进一个距离, 连续旋转就形成一段螺旋. 同一片桨叶旋转一圈所形成的螺旋的距离, 就称为螺距或桨距.";
		
		langDict["inPropbladeText"]="桨叶数";
		langDict["inPropbladeTextHelp"]="桨叶数量, 可以认为螺旋桨的拉力系数和功率系数与桨叶数目成正比.";

		langDict["inPropDiaUnitText"]="英寸";	
		langDict["inPropPitchUnitText"]="英寸";
		
			
		//其他
		langDict["inMotorBrandSelText"]="*自定义.."
		langDict["inChosenSelText"]="请选择.."
		langDict["inChosenCustomText"]="*自定义.."	
		langDict["inChosenCommonText"]="*常用...";
		
		langDict["inChoNotText"]="(*选填)";
		langDict["inChoWeightText"]="重量 &nbsp;";	

		//输出栏
		//基本信息输出
		langDict["outCalcText"]="计算 ！";
		langDict["outBasInfoText"]="基本信息";
		langDict["outBasInfoTextHelp"]="多旋翼最基本的各项性能指标";
		
		langDict["outHoverTimeText"]="悬停时间";
		langDict["outHoverTimeTextHelp"]="飞行器在空中悬停(螺旋桨总升力等于重力, 多旋翼受力平衡, \n在空中定点停留)时, 电池从满电量消耗至20%电量(对锂电池, \n单节电芯从满电4.2V, 放电至3.7V)持续的时间";	
		
		langDict["outLoadWeightText"]="剩余负载";
		langDict["outLoadWeightTextHelp"]="曾加飞机负载重量直到油门杆到达90%时产生的总升力刚好能维持悬停, \n也可以认为是90%油门时各个桨叶产生的总升力减去飞机重量, \n注意：10%油门余量为了保证飞机的正常姿态稳定与抵抗扰动";
		
		langDict["outFlyAltText"]="最大起飞海拔";
		langDict["outFlyAltTextHelp"]="随着海报高度的增加空气密度会下降, 等转速下产生的升力减小, \n海拔增加到某高度, 当使用90%油门杆时飞机刚好能够起飞(总升力=重力), 此海拔高度定义为多旋翼的最大起飞海拔\n注意：10%油门余量为了保证飞机的正常姿态稳定与抵抗扰动";	
		
		langDict["outFlyRangeText"]="单程飞行距离";
		langDict["outFlyRangeTextHelp"]="飞行器单程最远能够水平飞行的距离,不考虑飞回起飞点, 该值与速度、阻力系数(气动外形决定)和倾斜角度相关, 是最优的飞行策略下得到结果";
			
		langDict["outForSpeedText"]="最大前飞速度";
		langDict["outForSpeedTextHelp"]="飞行器最快能够维持的前飞速度, 该值与剩余动力, 阻力系数(气动外形决定)等因素相关";
		
		langDict["outMultiText"]="&nbsp;&nbsp;多旋翼";
		
		
		langDict["outShareText"]="分享";
		langDict["outShareTextHelp"]="您可以把性能评估结果分享给好友";
		
		//详细信息输出	
		langDict["outDetInfoText"]="详细信息";		

		//悬停时的性能输出
		langDict["outHoverPerfText"]="悬停性能";
		langDict["outHoverPerfTexthelp"]="飞行器悬停时的各项性能指标";
		
		langDict["outHovTimeText"]="悬停时间";
		langDict["outHovTimeTextHelp"]="飞行器在空中悬停(螺旋桨总升力等于重力, 多旋翼受力平衡, \n在空中定点停留)时, 电池从满电量消耗至20%电量(对锂电池, \n单节电芯从满电4.2V, 放电至3.7V)持续的时间";	
		
		langDict["outHovThrPercText"]="油门百分比";
		langDict["outHovThrPercTextHelp"]="维持悬停(螺旋桨总升力等于重力, 多旋翼受力平衡, \n在空中定点停留)时, 遥控器油门杆所处位置(电调输出PWM控制信号大小)百分比例. \n注意：电调通常会带有死区和饱和, 油门杆实际位置会存在偏差";
			
		langDict["outHovMotCurText"]="电调电流";
		langDict["outHovMotCurTextHelp"]="悬停状态时, 单臂(单个电池-电调-电机回路)的等效电流大小";
			
		langDict["outHovMotRPMText"]="电机转速";
		langDict["outHovMotRPMTextHelp"]="悬停时电机(螺旋桨)的旋转速度, 单位是转每分钟";	
		
		langDict["outHovMotPwrText"]="电机输出功率";
		langDict["outHovMotPwrTextHelp"]="电机螺旋桨系统的输出机械功率, 等于电机扭矩乘以转速, \n其中电机扭矩是由螺旋桨转动导致空气反作用力产生的";	
		
		langDict["outHovBattVolText"]="电池输出电压";
		langDict["outHovBattVolTextHelp"]="电池平均输出电压, 注意：随着电量减少, 电池输出电压会下降, 同时大电流会使电池内阻分去部分电压, 使输出电压比满电压低";	
		
		langDict["outHovBattCurText"]="电池输出电流";
		langDict["outHovBattCurTextHelp"]="电池端输出的电流的总和, 包含各个机臂的电机电调电流以及飞控的电流消耗";	
		
		langDict["outHovEffText"]="能量效率";
		langDict["outHovEffTextHelp"]="飞机机械能转换效率：实际机械功率(电机输出功率之和)除以电池端输出的电功率(电池输出电压乘以输出电流)";	
			
		
		//最大油门性能输出
		langDict["outMaxThrPerfText"]="最大油门性能";
		langDict["outMaxThrPerfTextHelp"]="飞行器在满油门(遥控器油门杆推到最高位置, 电调以最大电压输出)状态下各项性能指标";
		
		langDict["outMaxTimeText"]="飞行时间";
		langDict["outMaxTimeTextHelp"]="飞行器在最大油门状态下, 电池从满电量消耗至20%电量(对锂电池, \n单节电芯从满电4.2V, 放电至3.7V)持续的时间";
		
		langDict["outMaxLiftText"]="总升力";
		langDict["outMaxLiftTextHelp"]="飞行器在最大油门状态下, 电机满速转动时所有螺旋桨产生的总升力大小";
		
		langDict["outMaxMotCurText"]="电机电流";
		langDict["outMaxMotCurTextHelp"]="飞行器在最大油门状态下, 单臂(单个电池-电调-电机回路)的等效电流大小";
		
		langDict["outMaxMotRPMText"]="电机转速";
		langDict["outMaxMotRPMTextHelp"]="飞行器在最大油门状态下, 电机(螺旋桨)的每分钟转过的圈数";
		
		langDict["outMaxMotPwrText"]="电机输出功率";
		langDict["outMaxMotPwrTextHelp"]="电机螺旋桨系统的输出机械功率, 等于电机扭矩乘以转速, \n其中电机扭矩是由螺旋桨转动导致空气反作用力产生的";
		
		langDict["outMaxBattVolText"]="电池输出电压";
		langDict["outMaxBattVolTextHelp"]="电池平均输出电压, 注意：随着电量减少, 电池输出电压会下降, 同时大电流会使电池内阻分去部分电压, 使输出电压比满电压低";
		
		langDict["outMaxBattCurText"]="电池输出电流";
		langDict["outMaxBattCurTextHelp"]="电池端输出的电流的总和, 包含各个机臂的电机电调电流以及飞控的电流消耗";
		
		langDict["outMaxEffText"]="能量效率";
		langDict["outMaxEffTextHelp"]="飞机机械能转换效率：实际机械功率(电机输出功率之和)除以电池端输出的电功率(电池输出电压乘以输出电流)";



		//整体性能输出	
		langDict["outIntPerfText"]="整体性能";	
		langDict["outIntPerfTextHelp"]="飞行器在一般飞行状态下各项性能指标";

		langDict["outTotGenFlyText"]="正常使用";
		langDict["outTotGenFlyTextHelp"]="飞行器在一般飞行状态下(假设飞机以0.5m/s速度平飞)时, 飞行器的续航时间";
		
		langDict["outTotRemLoadText"]="剩余载重";
		langDict["outTotRemLoadTextHelp"]="曾加飞机负载重量直到油门杆到达90%时产生的总升力刚好能维持悬停, \n也可以认为是90%油门时各个桨叶产生的总升力减去飞机重量, \n注意：10%油门余量为了保证飞机的正常姿态稳定与抵抗扰动";
		
		langDict["outTotMaxAltText"]="最大起飞海拔";
		langDict["outTotMaxAltTextHelp"]="随着海报高度的增加空气密度会下降, 等转速下产生的升力减小, \n海拔增加到某高度, 当使用90%油门杆时飞机刚好能够起飞(总升力=重力), 此海拔高度定义为多旋翼的最大起飞海拔\n注意：10%油门余量为了保证飞机的正常姿态稳定与抵抗扰动";
		
		langDict["outTotMaxTiltText"]="最大倾斜角度";
		langDict["outTotMaxTiltTextHelp"]="飞行器以固定倾角水平前飞情况下, 能达到的最大倾角大小";
		
		langDict["outTotMaxSpeedText"]="最大平飞速度";
		langDict["outTotMaxSpeedTextHelp"]="在规定的气动外形下, 飞行器的最大平飞速度";
		
		//langDict["outTotMaxClimbAcText"]="最大爬升加速度";
		//langDict["outTotMaxClimbAcTextHelp"]="飞行器满油门竖直方向爬升时, 能够产生的最大竖直加速度大小";

		langDict["outTotWeightText"]="整机重量";
		langDict["outTotWeightTextHelp"]="飞机的整体重量，根据输入的各个配件型号参数估计得到";
		
		langDict["outTotMaxRangText"]="单程飞行距离";
		langDict["outTotMaxRangTextHelp"]="在规定的气动外形下, 飞行器能够飞行的最远距离";
		
		langDict["outTotWindResiText"]="抗风等级";
		langDict["outTotWindResiTextHelp"]="在规定的气动外形下, 飞行器能够承受的风力等级, ";
		
		langDict["outWindDegText"]="级";	



		langDict["reTureTitleText"]="误差反馈：本网站加入了自主学习校正算法，您反馈的数据(审核后)会用于校正我们的计算模型，使结果越来越准确。";
		langDict["reTrueLoTimeText"]="实际悬停时间";
		langDict["reTrueThrText"]="悬停油门";
		langDict["reTrueWeightText"]="整机重量";
		langDict["reTrueSpeedText"]="最大前飞速度";
		langDict["reTrueDistText"]="单程飞行距离";
		langDict["reTrueMsgText"]="其他误差 / 器件库缺失 / 意见或建议 / 希望增加的功能 / 联系方式";
		langDict["reTrueSendText"]="提交反馈";
		langDict["reTrueEmailText"]="邮箱";
		langDict["reTrueNoMsgErr"]="无有效数据反馈，点击确定返回";
		langDict["reTrueMsgSucc"]="感谢您的反馈，数据已提交。请保证邮箱填写正确，方便我们尽可能快地联系您。";



		langDict["outMathModelText"]='控制模型&nbsp;&nbsp;(<a  target="_blank" href="js/MathModelDocEn.pdf">说明文档</a>)(<a  target="_blank" href="js/FlyevalMultiCopterMathModel.pdf">课件</a>)';
		langDict["outTotMassText"]="多旋翼总质量";
		langDict["outGText"]="重力加速度";
		langDict["outInMatText"]="转动惯量矩阵";
		langDict["outInMat1Text"]="J=diag(J<sub>xx</sub>, J<sub>yy</sub>, J<sub>zz</sub>)";		
		langDict["outdMcText"]="多旋翼机身半径(1/2轴距)";
		langDict["outCtText"]="螺旋桨推力系数(T<sub>p</sub>/&#969;²)";
		langDict["outCmText"]="螺旋桨力矩系数(M<sub>p</sub>/&#969;²)";
		langDict["outCRText"]="油门(σ)到电机稳态转速(&#969;<sub>ss</sub>)";
		langDict["outWbText"]="&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;( &#969;<sub>ss</sub>=C<sub>R</sub>*σ+&#969;<sub>b</sub> )";		
		langDict["outJmText"]="电机螺旋桨转动惯量";
		langDict["outTmText"]="电机响应时间常数";
		langDict["outCdText"]="多旋翼空气阻力系数(D/v²)";




		//逆向建模
		langDict["uiDesignText"]="<span style='color:#f00;'>设计 (Beta)<span>";
		langDict["reCopterTypeText"]="造型结构";
		langDict["reCopterTypeOp0Text"]="三旋翼";
		langDict["reCopterTypeOp1Text"]="四旋翼";
		langDict["reCopterTypeOp2Text"]="六旋翼";
		langDict["reCopterTypeOp3Text"]="八旋翼";
		langDict["reCopterTypeOp4Text"]="十八旋翼";
		langDict["reCopterTypeOp5Text"]="三轴六旋翼";
		langDict["reCopterTypeOp6Text"]="四轴八旋翼";
		langDict["reCopterTypeOpOtherText"]="其他构型(付费)";
		langDict["OtherTypeAlertText"]="这是一个付费项目，您可以通过邮件或公共号联系我们，给出构型与性能需求，我们会为你计算最优的解决方案。";		
		langDict["reTotWeiText"]="整机重量";
		langDict["reHovTimeText"]="悬停时间";
		langDict["reAltText"]="飞行海拔";
		langDict["reDesignText"]="设计用途";
		langDict["reDesignOp0Text"]="悬停飞行";
		langDict["reDesignOp1Text"]="最大载重"
		langDict["reDesignOp2Text"]="机动特技";
		langDict["reDesignOp3Text"]="航拍摄影";
		langDict["reDesignOp4Text"]="高速前飞";
		langDict["reDesignOp5Text"]="植保植保";
		langDict["reDesignOp6Text"]="货运运输";
		langDict["reDesignOp7Text"]="行业巡检";
		langDict["reDesignOp8Text"]="勘探侦查";
		
		langDict["reBatDensText"]="电池密度";
		langDict["reCalcText"]="逆向求解！";
		langDict["reItemOutText"]="推荐配置";
		
		langDict["reTabNumText"]="序号";
		langDict["reTabMotText"]="电机型号";
		langDict["reTabEscText"]="电调型号";
		langDict["reTabPropText"]="桨型号";
		langDict["reTabBattText"]="电池型号";
		langDict["reTabFrSzText"]="机架轴距";
		langDict["reTabHvTmText"]="悬停时间";
		langDict["reTabRmLdText"]="剩余载重";
		langDict["reTotWeiText"]="总重量";
		
		//langDict[""]="";
		
			
		//错误提示
		langDict["errValTooSmall"]="错误：输入值太小, 请重新输入. ";
		langDict["warValTooSmall"]="警告：输入值偏小. "	;		
		langDict["tipAttUnit"]="注意：这里的单位是 ";	
		langDict["errNoNum"]="错误：输入数值格式不正确, 请重新输入.";
		langDict["errPosiNum"]="错误：输入值应该为正.";
		langDict["errNumBigTh"]="错误：输入值应该大于 ";
		langDict["errNumSmalTh"]="错误：输入值应该小于 ";
		langDict["errNumBtw"]="错误：输入值应该在";
		langDict["errNumBtw0"]="到";
		langDict["errNumBtw1"]="之间.";
		
		langDict["errMotParaMiss"]="错误: 请补充完整电机参数.";
		langDict["errPropParaMiss"]="错误: 请补充完整螺旋桨参数.";	
		langDict["errESCParaMiss"]="错误: 请补充完整电子调速器(电调)参数.";
		langDict["errBattParaMiss"]="错误: 请补充完整电池参数.";		


		langDict["contactInfoText"]=" \
			<h2><strong>联系方式</strong></h2>  \
	    <div class='bg'></div>  \
	    <p>北京市 海淀区 学院路37号 北京航空航天大学<br>  \
	     新主楼 E603.</p>  <br>\
	    <p><strong>电话：</strong> 86-10-82338464;<br> \
	       <strong>传真：</strong> 86-10-82338414;<br>\
	       <strong>邮箱：</strong><br>\
	       全&nbsp;&nbsp;权 副教授：</strong> <a href='Mailto:qq_buaa@buaa.edu.cn?subject=Contact from flyeval.com'>qq_buaa@buaa.edu.cn</a>;<br> \
	       戴训华 博士 &nbsp;： <a href='Mailto:dai@buaa.edu.cn?subject=Contact from flyeval.com'>dai@buaa.edu.cn</a>;<br> \
	       史东杰 硕士 &nbsp;： <a href='Mailto:djshi@buaa.edu.cn?subject=Contact from flyeval.com'>djshi@buaa.edu.cn</a>;\
	    </p>  	\
	    	<p>\
	       <strong>微信扫描下面二维码关注我们(公众号:buaarfly), 获取更多的教程与资讯并可以直接与我们交流。</strong>\
	      </p> \
		";
		
		langDict["contactMsgNaEmErr"]="请填写完整你的姓名、邮箱以及信息，以便我们及时给你答复。"
		langDict["contactMsgSend"]="谢谢. 您的留言我们已经收到，我们将会尽快给您回复。 "	
		langDict["contactEmailFormErr"]	="邮箱格式错误，请检查输入的邮箱地址是否正确。"
		langDict["contactTitleText"]="\
	      <h2>给我们留言</h2>  \
	      <p>我们的网站算法和数据库都是经过尽心设计和准备的，但由于网站刚推出不久，必然会存在较多的问题。为了让我们的网站更加快速地发展，欢迎大家将使用中遇到的问题，或者对网站建设意见建议，或者其他任何问题留言给我们，我们将会尽快回复。</p>  \
		";

		langDict["contactNameText"]="<strong>姓名</strong>";
		langDict["contactEmailText"]="<strong>邮箱</strong>";	
		langDict["contactCompText"]="<strong>公司</strong>";
		langDict["contactSubjText"]="<strong>主题</strong>";		
		langDict["contactMsgText"]="<strong>留言</strong>";
		langDict["contSendMsgText"]="发送消息";

		
		ErrCode=new Array();
		ErrCode["0"]="错误：<br>";
		ErrCode["1"]="* 电流过大,请检查电机或者螺旋桨选择是否正确.";
		ErrCode["2"]="* 电流超过电调电流上限.";
		ErrCode["3"]="* 电流超过电池限制.";
		ErrCode["4"]="* 整机重量过大,无法安全起飞.";
		ErrCode["5"]="* 机身与螺旋桨不匹配.";
		ErrCode["6"]="* 飞行高度过高.";
		ErrCode["7"]="* 数据库无法连接.";
		ErrCode["8"]="* 数据传输错误.";	
		ErrCode["9"]="* 电池电压大于电调电压上限，请检查电调或电池匹配.";	
		ErrCode["9"]="* 没有匹配的结果，请修改配置";
	
		ErrCode["30"]="警告：<br>";
		ErrCode["31"]="* 为确保机动性和抗扰性, 油门建议小于80%.";
		ErrCode["32"]="* 飞行器效率很低.";
		ErrCode["33"]="* 续航时间不合理,无完全符合的结果,输出靠近要求的配置";

		ShareDef=langDict["descrip"];
		ShareMsg=["我的多旋翼可以悬停","分钟, 击败了","%的多旋翼。网站计算结果非常准确, 快来测试你的无人机的各项性能吧！"];

		//品牌中文名向量	
		BatteryLang=["","格氏电池","亚拓","","","","多好达","","次世代","双天","达普","鹰牌","","","","赤道","花牌","","海波浪","劲驰天下","酷点","狮子","","","","尖峰动力","富力","","","思凯利","","世豹","","","","","野蝎子","","有棵树","","巴毅"];

		MotorLang=["","风神","","","","","黑魔法","城堡","猎豹","眼镜蛇","塞隆","","大疆","","双天","戴蒙德","螃蟹王国 ","","","银燕","","恩格尔","","","","","","","菲摩斯","飞速达","嘉迪","泰世","","","基爱斯","骇客","台风","恒力源","","","","","","飓风","","开普发","科达","","","","豹子","","","","好贝","","迷航","","","","","","","","","","","","","","昆腾","","","","","","天蝎星","","朗宇","三普","","塔罗","","腾翔","雷虎","老虎电机","雄猫","","三力","","","","","","","新西达",""];

		ESCLang=["通用","","","","","","","","奔牛","","丹锂","大疆","双天","","螃蟹王国","银燕","","","","","飞盈佳乐","菲摩斯","嘉迪","","","好盈","","","","","","","","","","天蝎星","","","","老虎电机","飞越","","雄猫","","","","","新西达","","有棵树","中特威"];

		PropellerLang=["","","","","植保DIY碳桨","折叠碳桨","大疆","双天","","","","","乾丰","","","","","","","","","","","","","","","","","老虎电机","","","","","","","",""];

	}
}
