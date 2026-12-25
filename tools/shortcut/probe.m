#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#import <objc/message.h>
#import <dlfcn.h>
int main(int c,char**v){@autoreleasepool{
 for(NSString*p in @[@"WorkflowKit",@"ActionKit",@"ContentKit",@"WorkflowUI"])NSLog(@"%@ %p",p,dlopen([[NSString stringWithFormat:@"/System/Library/PrivateFrameworks/%@.framework/%@",p,p] UTF8String],RTLD_NOW));
 Class R=NSClassFromString(@"WFActionRegistry");id r=((id(*)(id,SEL))objc_msgSend)(R,sel_registerName("sharedRegistry"));
 for(NSString*id0 in @[@"is.workflow.actions.filter.health.quantity",@"is.workflow.actions.filter.files",@"is.workflow.actions.format.date",@"is.workflow.actions.setclipboard",@"is.workflow.actions.openapp",@"is.workflow.actions.properties.health.quantity",@"is.workflow.actions.text.combine"]){@try{
  id a=((id(*)(id,SEL,id,id))objc_msgSend)(r,sel_registerName("createActionWithIdentifier:serializedParameters:"),id0,@{});
  printf("== %s -> %s\n",id0.UTF8String,[[a description] UTF8String]);
  id d=((id(*)(id,SEL))objc_msgSend)(a,sel_registerName("definition"));printf("%s\n",[[d description] UTF8String]);
  for(id q in ((id(*)(id,SEL))objc_msgSend)(a,sel_registerName("parameters")))printf("  P %s %s\n",[[q valueForKey:@"key"] UTF8String],class_getName([q class]));
 }@catch(NSException*e){printf("ERR %s %s\n",id0.UTF8String,e.reason.UTF8String);}}
}return 0;}
