"""Writes the "Daybreak steps" shortcut (unsigned). It reads steps per day and sleep from Apple Health and copies them. Nothing is sent anywhere."""
import plistlib,sys,uuid
U=lambda n:str(uuid.uuid5(uuid.NAMESPACE_URL,'daybreak/'+n)).upper()
OBJ='\ufffc'
def act(i,**p):return {'WFWorkflowActionIdentifier':'is.workflow.actions.'+i,'WFWorkflowActionParameters':p}
def out(n,name):return {'Type':'ActionOutput','OutputUUID':U(n),'OutputName':name}
def att(a):return {'Value':a,'WFSerializationType':'WFTextTokenAttachment'}
def text(*parts):
    s='';at={}
    for p in parts:
        if isinstance(p,str):s+=p
        else:at['{%d, 1}'%len(s)]=p;s+=OBJ
    return {'Value':{'string':s,'attachmentsByRange':at},'WFSerializationType':'WFTextTokenString'}
def item(prop,fmt=None):
    ag=[{'Type':'WFPropertyVariableAggrandizement','PropertyName':prop}]
    if fmt:ag.append({'Type':'WFDateFormatVariableAggrandizement','WFDateFormatStyle':'Custom','WFDateFormat':fmt})
    return {'Type':'Variable','VariableName':'Repeat Item','Aggrandizements':ag}
def find(n,kind,days,**more):
    return act('filter.health.quantity',UUID=U(n),WFContentItemFilter={'WFSerializationType':'WFContentPredicateTableTemplate','Value':{
        'WFActionParameterFilterPrefix':1,'WFContentPredicateBoundedDate':False,'WFActionParameterFilterTemplates':[
        {'Bounded':True,'Operator':4,'Property':'Type','Removable':False,'Values':{'Enumeration':{'Value':kind,'WFSerializationType':'WFStringSubstitutableState'}}},
        {'Bounded':True,'Operator':1001,'Property':'Start Date','Removable':False,'Values':{'Number':str(days),'Unit':16}}]}},**more)
def each(n,src,line):
    g=U(n+'g')
    return [act('repeat.each',GroupingIdentifier=g,WFControlFlowMode=0,WFInput=att(out(src,'Health Samples'))),
            act('gettext',UUID=U(n+'t'),WFTextActionText=line),
            act('repeat.each',GroupingIdentifier=g,WFControlFlowMode=2,UUID=U(n))]
D='yyyy-MM-dd';T="yyyy-MM-dd'T'HH:mm"
A=[act('comment',WFCommentActionText='Copies your steps and sleep from Apple Health for the Daybreak app. Nothing leaves your iPhone.'),
   find('steps','Steps',14,WFHKSampleFilteringGroupBy='Day'),*each('r1','steps',text('steps ',item('Start Date',D),' ',item('Value'))),
   find('sleep','Sleep',14),*each('r2','sleep',text('sleep ',item('Start Date',T),' ',item('End Date',T),' ',item('Value'))),
   act('gettext',UUID=U('all'),WFTextActionText=text('daybreak-health 1\n',out('r1','Repeat Results'),'\n',out('r2','Repeat Results'))),
   act('setclipboard',WFInput=att(out('all','Text')))]
W={'WFWorkflowMinimumClientVersion':900,'WFWorkflowMinimumClientVersionString':'900','WFWorkflowClientVersion':'2607.1.3','WFWorkflowHasOutputFallback':False,'WFWorkflowHasShortcutInputVariables':False,
   'WFWorkflowIcon':{'WFWorkflowIconStartColor':4251333119,'WFWorkflowIconGlyphNumber':59511},'WFWorkflowImportQuestions':[],'WFWorkflowInputContentItemClasses':[],'WFWorkflowOutputContentItemClasses':[],'WFWorkflowTypes':[],'WFQuickActionSurfaces':[],'WFWorkflowActions':A}
plistlib.dump(W,open(sys.argv[1],'wb'),fmt=plistlib.FMT_BINARY if len(sys.argv)>2 else plistlib.FMT_XML)
